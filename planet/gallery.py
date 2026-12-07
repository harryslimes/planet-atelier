#!/usr/bin/env python3
"""Gallery metadata and thumbnails for published worlds.

Each published world gets worlds/<id>/meta.json (small, read by the gallery
page) and thumb.png (captured in the real WebGL viewer). Run directly to
backfill every world that lacks them.
"""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from world import atomic_json

WEB=Path(__file__).resolve().parent/'web'
THUMB_VIEW=[.42,.38,.82]


def catalog_entries():
 path=WEB/'worlds/index.json'
 return {w['id']:w for w in json.loads(path.read_text())['worlds']} if path.exists() else {}


def write_meta(world_id,entry=None,browser_url='http://127.0.0.1:8095',thumbnail=True):
 folder=WEB/'worlds'/world_id;planet=folder/'planet.json'
 entry=entry or catalog_entries().get(world_id,{})
 meta=dict(id=world_id,status=entry.get('status','ready' if planet.exists() else 'failed'),title=entry.get('title') or world_id,
  started=entry.get('started'),finished=entry.get('finished'),url=f'./?world={world_id}',test_run=world_id.startswith('debug-') or (folder/'TEST').exists())
 if planet.exists():
  w=json.loads(planet.read_text());b=w.get('benchmark') or {};m=w.get('metrics') or {}
  results=b.get('requirement_results') or []
  meta.update(title=w.get('title') or meta['title'],mode='workspace' if w.get('benchmark_mode')=='open-workspace' or b.get('foundation') else 'recipes',
   prompt=b.get('original_prompt') or w.get('user_prompt') or w.get('brief') or '',voxels=m.get('voxels'),
   checks=dict(passed=sum(r['passed'] for r in results),total=len(results)) if results else None,
   stopped_early=bool(b.get('stopped_early')),finished=meta['finished'] or planet.stat().st_mtime)
  perf=folder/'performance.json'
  if perf.exists():
   p=json.loads(perf.read_text());r=p.get('requests') or {}
   meta.update(wall_seconds=p.get('wall_seconds'),output_tokens=r.get('completion_tokens'),model=p.get('model'))
  thumb=folder/'thumb.png'
  if thumbnail and not thumb.exists():
   from browser import Browser
   try:
    browser=Browser(browser_url)
    try:browser.inspect(planet,THUMB_VIEW,thumb,overview=True)
    finally:browser.close()
   except Exception as e:meta['thumb_error']=f'{type(e).__name__}: {e}'  # metadata is still written without a preview
  if thumb.exists():meta['thumb']=f'worlds/{world_id}/thumb.png'
  if (folder/'map.png').exists():meta['map']=f'worlds/{world_id}/map.png'
 atomic_json(folder/'meta.json',meta);return meta


def main():
 entries=catalog_entries()
 for folder in sorted((WEB/'worlds').iterdir()):
  if not folder.is_dir():continue
  if (folder/'meta.json').exists() and (folder/'thumb.png').exists() and '--force' not in sys.argv:continue
  t=time.time()
  try:meta=write_meta(folder.name,entries.get(folder.name))
  except Exception as e:print(folder.name,'failed',type(e).__name__,e);continue
  print(folder.name,meta['status'],'thumb' if meta.get('thumb') else 'no thumb',f'{time.time()-t:.1f}s',flush=True)


if __name__=='__main__':main()
