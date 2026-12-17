import os
import hashlib
import json
from pathlib import Path
import shlex
import zipfile

BASE=Path(__file__).resolve().parent
SOURCE=BASE.parents[1]
RELEASE=os.environ.get('CHAT_RELEASE','github-guided1')
with zipfile.ZipFile(BASE/'chat-release.zip','w',zipfile.ZIP_DEFLATED) as archive:
    archive.write(SOURCE/'azure_chat_server.py','azure_chat_server.py')
    archive.write(SOURCE/'scripts/research_chat_server.py','scripts/research_chat_server.py')
    for file in (SOURCE/'etl').glob('*'):
        if file.is_file(): archive.write(file,'etl/'+file.name)
    for name in ('modelo_web.json','academic_dimensions.json','analysis_manifest.json','analysis_snapshot.json'):
        archive.write(SOURCE/'data'/name,'data/'+name)
    for file in (SOURCE/'data/analysis/records').glob('*.json'):
        archive.write(file,'data/analysis/records/'+file.name)
digest=hashlib.sha256((BASE/'chat-release.zip').read_bytes()).hexdigest()
bootstrap=(BASE/'chat_bootstrap.py').read_text()
shell='''set -euo pipefail
mkdir -p /tmp/tacna-chat-home
export HOME=/tmp/tacna-chat-home
tar --no-same-owner -xzf /content/models/runtime.tar.gz -C /tmp
export PATH=/tmp/tacna-runtime/bin:$PATH
python -u -c BOOTSTRAP
'''.replace('BOOTSTRAP',shlex.quote(bootstrap))
account='sttacnademo64c56dff'
app='ca-tacna-chat'
env={'CHAT_RELEASE':RELEASE,'CHAT_PAYLOAD':'chat/'+RELEASE+'/chat-release.zip','CHAT_PAYLOAD_SHA256':digest,
     'PYTHONUNBUFFERED':'1'}
resources=[{'type':'Microsoft.App/containerApps','apiVersion':'2025-01-01','name':app,'location':'canadacentral',
    'identity':{'type':'SystemAssigned'},'properties':{
        'managedEnvironmentId':"[resourceId('Microsoft.App/managedEnvironments','cae-tacna-demo')]",
        'workloadProfileName':'Consumption',
        'configuration':{'activeRevisionsMode':'Single','ingress':{'external':True,'targetPort':8765,'transport':'auto','allowInsecure':False},
                         'secrets':[{'name':'bridge-token','value':"[parameters('bridgeToken')]"}]},
        'template':{'revisionSuffix':RELEASE,'containers':[{'name':'research-chat',
            'image':'docker.io/ollama/ollama@sha256:9bf419c49d31dc4b82f994967c9b4b8804afab3d943682b3540b9db131bdfd73',
            'command':['/bin/bash','-c'],'args':[shell],'resources':{'cpu':4,'memory':'8Gi'},
            'env':[{'name':k,'value':v} for k,v in env.items()]+[{'name':'TACNA_CHAT_TOKEN','secretRef':'bridge-token'}],
            'volumeMounts':[{'volumeName':'models','mountPath':'/content/models'}],
            'probes':[{'type':'Startup','httpGet':{'path':'/healthz','port':8765},'periodSeconds':10,'failureThreshold':60},
                      {'type':'Readiness','httpGet':{'path':'/healthz','port':8765},'periodSeconds':10,'failureThreshold':3}]}],
            'volumes':[{'name':'models','storageName':'model-cache','storageType':'AzureFile'}],
            'scale':{'minReplicas':1,'maxReplicas':1,'rules':[{'name':'http','http':{'metadata':{'concurrentRequests':'1'}}}]}}}},
    {'type':'Microsoft.Authorization/roleAssignments','apiVersion':'2022-04-01',
     'name':"[guid(resourceGroup().id,'tacna-chat-read-artifacts')]",
     'scope':f"[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers','{account}','default','capturas')]",
     'dependsOn':[f"[resourceId('Microsoft.App/containerApps','{app}')]"],
     'properties':{'roleDefinitionId':"[subscriptionResourceId('Microsoft.Authorization/roleDefinitions','2a2b9908-6ea1-4ae2-8e65-a410df84e7d1')]",
                   'principalId':f"[reference(resourceId('Microsoft.App/containerApps','{app}'),'2025-01-01','Full').identity.principalId]",'principalType':'ServicePrincipal'}}]
template={'$schema':'https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#','contentVersion':'1.0.0.0',
          'parameters':{'bridgeToken':{'type':'secureString'}},'resources':resources}
(BASE/'chat-infra.json').write_text(json.dumps(template,indent=2))
summary=json.loads((SOURCE/'data/analysis_snapshot.json').read_text(encoding='utf-8'))
from collections import Counter
print(json.dumps({'release':RELEASE,'bytes':(BASE/'chat-release.zip').stat().st_size,'states':dict(Counter(r['processing_status'] for r in summary['records']))}))
