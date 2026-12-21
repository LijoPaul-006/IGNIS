import getpass,os,sys,warnings,re
from pathlib import Path
warnings.simplefilter('error',getpass.GetPassWarning)
target=Path(__file__).resolve().parent/'.env'
if not sys.stdin.isatty(): sys.exit('Run in Terminal.')
key=getpass.getpass('Paste NEW Adaption key (hidden), then press Return: ').strip()
if not re.fullmatch(r'pt_live_[A-Za-z0-9_-]{16,}',key): sys.exit('Unexpected key format. Nothing saved.')
try:
    fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
except FileExistsError:
    sys.exit('Existing .env preserved. Nothing changed.')
with os.fdopen(fd,'w') as f: f.write('ADAPTION_API_KEY='+key+'\n')
print('Saved IGNIS/.env privately. API connection not yet tested.')
