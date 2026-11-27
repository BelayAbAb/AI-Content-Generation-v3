from pathlib import Path
import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'pipeline'))

spec = importlib.util.spec_from_file_location('music_adapter', ROOT / 'pipeline' / 'music.py')
music_adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(music_adapter)
spec2 = importlib.util.spec_from_file_location('shots_adapter', ROOT / 'pipeline' / 'shots.py')
shots_adapter = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(shots_adapter)


def test_ace_step_response_envelope_accepts_list_data():
    assert music_adapter._unwrap({'data': [{'task_id': 'abc'}], 'code': 200}) == [{'task_id': 'abc'}]


def test_ace_step_result_json_string_is_parsed():
    result = music_adapter._parse_result('[{"file":"/v1/audio?path=%2Ftmp%2Fa.wav","status":1}]')
    assert result['file'].startswith('/v1/audio?path=')


def test_wan_command_uses_official_ti2v_cli_contract(tmp_path, monkeypatch):
    repo = tmp_path / 'Wan2.2'
    checkpoint = tmp_path / 'Wan2.2-TI2V-5B'
    repo.mkdir(); checkpoint.mkdir()
    image = tmp_path / 'frame.png'; image.write_bytes(b'fake-image')
    output = tmp_path / 'shot.mp4'
    monkeypatch.setenv('WAN_PYTHON', 'python')
    command = shots_adapter._wan_cli_command(repo, checkpoint, image, 'cinematic historical scene', 123, 8, output)
    assert command[:3] == ['python', str(repo / 'generate.py'), '--task']
    assert 'ti2v-5B' in command
    assert '--image' in command and str(image) in command
    assert '--save_file' in command and str(output) in command
    frame_count = int(command[command.index('--frame_num') + 1])
    assert (frame_count - 1) % 4 == 0


def test_ace_step_async_lifecycle_downloads_audio(tmp_path, monkeypatch):
    import asyncio
    import json

    calls = []
    audio_bytes = b'RIFF' + (b'0' * 2048)

    class FakeResponse:
        def __init__(self, payload=None, content=b''):
            self._payload = payload
            self.content = content
            self.headers = {'content-type': 'audio/wav'}
        def raise_for_status(self):
            return None
        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            return False
        async def post(self, url, json=None):
            calls.append((url, json))
            if url.endswith('/release_task'):
                return FakeResponse({'data': {'task_id': 'task-123'}, 'code': 200})
            return FakeResponse({'data': [{'task_id': 'task-123', 'status': 1, 'result': '[{"file":"/v1/audio?path=%2Ftmp%2Fscore.wav","dit_model":"acestep-v15-turbo"}]'}], 'code': 200})
        async def get(self, url, timeout=None):
            calls.append((url, timeout))
            return FakeResponse(content=audio_bytes)

    monkeypatch.setattr(music_adapter.httpx, 'AsyncClient', FakeClient)
    monkeypatch.setenv('ACE_STEP_API_URL', 'http://localhost:8001')
    monkeypatch.setenv('ACE_STEP_API_KEY', 'test-secret')
    monkeypatch.setenv('ACE_STEP_POLL_SECONDS', '1')
    output = tmp_path / 'score.wav'
    model, task_id = asyncio.run(music_adapter._generate_with_ace('cinematic instrumental', 63, 42, output))
    assert task_id == 'task-123'
    assert model == 'acestep-v15-turbo'
    assert output.read_bytes() == audio_bytes
    assert calls[0][0].endswith('/release_task')
    assert calls[1][0].endswith('/query_result')
    assert calls[2][0] == 'http://localhost:8001/v1/audio?path=%2Ftmp%2Fscore.wav'


def test_cloudflare_flux2_uses_multipart_reference_api(monkeypatch):
    import asyncio
    import common

    captured = {}
    class FakeResponse:
        content = b"\xff\xd8\xff\xe0fake-jpeg"
        headers = {"content-type": "image/jpeg"}
        def raise_for_status(self): return None
    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
        async def post(self, url, headers=None, files=None, data=None, json=None):
            captured.update(url=url, headers=headers, files=files, data=data, json=json)
            return FakeResponse()
    monkeypatch.setattr(common.httpx, 'AsyncClient', FakeClient)
    monkeypatch.setenv('CLOUDFLARE_ACCOUNT_ID', 'account')
    monkeypatch.setenv('CLOUDFLARE_API_TOKEN', 'token')
    monkeypatch.setenv('CLOUDFLARE_IMAGE_MODEL', '@cf/black-forest-labs/flux-2-klein-4b')
    monkeypatch.setenv('CLOUDFLARE_IMAGE_WIDTH', '1536')
    monkeypatch.setenv('CLOUDFLARE_IMAGE_HEIGHT', '864')
    monkeypatch.setenv('CLOUDFLARE_REFERENCE_CONDITIONING', '0')
    content, model = asyncio.run(common.cloudflare_image('historical scene', 123))
    assert content.startswith(b"\xff\xd8")
    assert model.endswith('flux-2-klein-4b')
    assert captured['files']['prompt'] == (None, 'historical scene')
    assert captured['files']['width'] == (None, '1536')
    assert captured['files']['height'] == (None, '864')
    assert captured['json'] is None


def test_live_model_gateway_routes_images_to_cloudflare(monkeypatch):
    import asyncio
    from app import providers
    monkeypatch.setattr(providers.settings, 'ai_mode', 'live')
    monkeypatch.setattr(providers.settings, 'image_provider', 'cloudflare')
    async def fake_generate(self, task, prompt, params=None):
        return {'provider':'cloudflare-workers-ai','simulated':False,'asset_uri':'/assets/test.jpg'}
    monkeypatch.setattr(providers.CloudflareImageAdapter, 'generate', fake_generate)
    result = asyncio.run(providers.ModelGateway().generate('image','historical keyframe',{}))
    assert result['provider'] == 'cloudflare-workers-ai'
    assert result['simulated'] is False
    assert result['asset_uri'] == '/assets/test.jpg'


def test_cloudflare_flux2_resizes_reference_to_under_512px(tmp_path, monkeypatch):
    import asyncio
    from PIL import Image
    import common
    captured = {}
    class FakeResponse:
        content = b"\xff\xd8\xff\xe0fake-jpeg"
        headers = {"content-type": "image/jpeg"}
        def raise_for_status(self): return None
    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        async def __aenter__(self): return self
        async def __aexit__(self, *args): return False
        async def post(self, url, headers=None, files=None, data=None, json=None):
            captured.update(files=files)
            return FakeResponse()
    monkeypatch.setattr(common.httpx, 'AsyncClient', FakeClient)
    monkeypatch.setenv('CLOUDFLARE_ACCOUNT_ID', 'account')
    monkeypatch.setenv('CLOUDFLARE_API_TOKEN', 'token')
    monkeypatch.setenv('CLOUDFLARE_IMAGE_MODEL', '@cf/black-forest-labs/flux-2-klein-4b')
    monkeypatch.setenv('CLOUDFLARE_REFERENCE_CONDITIONING', '1')
    reference = tmp_path / 'reference.png'
    Image.new('RGB', (1200, 900), 'white').save(reference)
    asyncio.run(common.cloudflare_image('match this reference style', 7, reference))
    filename, binary, mime = captured['files']['input_image_0']
    assert filename == 'approved_reference.jpg'
    assert mime == 'image/jpeg'
    from io import BytesIO
    with Image.open(BytesIO(binary)) as image:
        assert max(image.size) <= 512
