from common import *
import asyncio,os,time

async def run():
 s=load_story(); total=sum(float(x['duration_seconds']) for x in s['shots'])
 words=sum(len(x['narration'].split()) for x in s['shots'])
 report={'title':s['project']['title'],'logline':s['project']['logline'],'audience':s['audience'],'duration_seconds':total,'shot_count':len(s['shots']),'narration_word_count_whitespace_split':words,'shots':[{'shot_id':x['shot_id'],'purpose':x['purpose'],'duration_seconds':x['duration_seconds'],'narration':x['narration'],'subtitle_en':x['subtitle_en']} for x in s['shots']]}
 (ROOT/'outputs').mkdir(exist_ok=True)
 (ROOT/'outputs'/'script_summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
 lines=[f"# {s['project']['title']}", '',f"**Logline:** {s['project']['logline']}",'',f"**Audience:** {s['audience']['who']}",'',f"**Intent:** {s['audience']['intended_feeling']}",'',f"**Runtime:** {total:g} seconds",'', '## Narration script (storyboard order)','']
 for sh in s['shots']:
  lines += [f"### {sh['shot_id']} — {sh['duration_seconds']} seconds",f"**Purpose:** {sh['purpose']}",'',sh['narration'],'',f"*English subtitle:* {sh['subtitle_en']}",'']
 (ROOT/'outputs'/'script.md').write_text('\n'.join(lines),encoding='utf-8')
 if os.getenv('SCRIPT_ASSIST','0')=='1' and os.getenv('GEMINI_API_KEY'):
  prompt=('Review this heritage short storyboard. Suggest concise improvements to the Amharic narration and story pacing. Do not invent facts or rewrite the source story. Return actionable suggestions by shot_id; do not claim audience feedback.\n\n'+json.dumps(s,ensure_ascii=False))
  start=time.perf_counter()
  try:
   response,model=await gemini_text(prompt,'script_review')
   (ROOT/'outputs'/'script_assistant_review.md').write_text(response,encoding='utf-8')
   log_call('script','gemini',model,{'task':'storyboard_review','prompt_hash':digest(prompt)},None,start,status='ok')
  except Exception as e:
   log_call('script','gemini',os.getenv('GEMINI_TEXT_MODEL','gemini-2.5-flash'),{'task':'storyboard_review'},None,start,status='failed',error=e)
   raise
 print(f"STORYBOARD VALIDATED: {len(s['shots'])} shots / {total:g}s / {words} Amharic narration tokens by whitespace split")
if __name__=='__main__':asyncio.run(run())
