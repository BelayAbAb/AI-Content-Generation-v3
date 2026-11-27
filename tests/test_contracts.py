from types import SimpleNamespace
from app.services import build_storyboard
from app.contracts import validate_contract
def test_generated_contract_is_valid():
 p=SimpleNamespace(title="Test")
 b={"concept":"A child finds a hidden garden","duration_seconds":60,"audience":"Family","genre":"Drama","style":"Cinematic","tone":"Hopeful","languages":["English"]}
 assert validate_contract(build_storyboard(p,b))==[]
