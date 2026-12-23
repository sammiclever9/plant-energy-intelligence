"""Run from any working directory: python /path/to/run.py"""
import json
from src.warehouse import build, ROOT
from src.forecast import run
def main():
    y,quality=build(); r=run(y,quality)
    out=ROOT/'outputs'; out.mkdir(exist_ok=True)
    (out/'studio.json').write_text(json.dumps(r,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
    (out/'evaluation.json').write_text(json.dumps({k:v for k,v in r.items() if k!='days'},indent=2,allow_nan=False)+'\n')
    print(json.dumps({'quality':quality,'model':r['model']['name'],'metrics':r['metrics']},indent=2))
if __name__=='__main__': main()
