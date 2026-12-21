import gzip, json, sys, tarfile, subprocess, tempfile
from urllib.request import Request, urlopen

name = sys.argv[1]
url = f'http://127.0.0.1:5000/v2/{name}/'
headers = {'Accept':'application/vnd.docker.distribution.manifest.v2+json, application/vnd.oci.image.manifest.v1+json'}
def get(path):
    return urlopen(Request(url+path, headers=headers),timeout=45)

m = json.load(get('manifests/latest'))
if 'manifests' in m:
    m = json.load(get('manifests/'+next(i['digest'] for i in m['manifests'] if i['platform']['architecture']=='amd64')))
size = raw = 0
for layer in m['layers']:
    size += layer['size']
    data = gzip.decompress(get('blobs/'+layer['digest']).read())
    raw += len(data)
print('SIZE',name,size,raw)
with tempfile.NamedTemporaryFile() as f:
    cid = subprocess.check_output(['docker','create',name],text=True).strip()
    subprocess.run(['docker','cp',cid+':/usr/local/bin/3proxy',f.name],check=True)
    subprocess.run(['docker','rm',cid],check=True)
    print('LINK',name,[x.strip() for x in subprocess.check_output(['readelf','-d',f.name],text=True).splitlines() if 'NEEDED' in x])
