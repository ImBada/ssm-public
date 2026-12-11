"""src.html -> ssm-main-wix.html, schedule-src.html -> ssm-schedule-wix.html

기본: 이미지 경로(assets/...)를 GitHub 공개 저장소의 jsDelivr CDN 주소로 바꾼다.
      assets/ 를 마지막으로 바꾼 커밋 해시로 고정하므로, 이미지를 바꿨다면 먼저 커밋·푸시한 뒤 빌드할 것.
--inline: 예전 방식. 이미지를 base64로 HTML 안에 넣는다(인터넷 CDN 없이도 동작, 파일이 커짐).

일정표는 Oengus API에서 지금 일정을 받아 SNAPSHOT으로 넣는다.
페이지는 열 때마다 Oengus에서 최신 일정을 다시 불러오고, 실패하면 이 SNAPSHOT을 보여준다.
"""
import base64, json, re, pathlib, subprocess, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
REPO = 'ImBada/ssm-public'
SCHEDULE_API = 'https://oengus.io/api/v2/marathons/SSM2027/schedules/for-slug/schedule'
pattern = r'src="(assets/[^"]+\.(?:svg|png))"'

if '--inline' in sys.argv:
    def rep(m):
        b = base64.b64encode((ROOT / m.group(1)).read_bytes()).decode()
        mime = 'image/png' if m.group(1).endswith('.png') else 'image/svg+xml'
        return f'src="data:{mime};base64,{b}"'
else:
    git = lambda *a: subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, text=True).stdout.strip()
    if git('status', '--porcelain', '--', 'assets'):
        sys.exit('assets/ 에 커밋하지 않은 변경이 있음. 커밋·푸시한 뒤 다시 빌드할 것.')
    commit = git('log', '-1', '--format=%H', '--', 'assets')
    if not git('branch', '-r', '--contains', commit):
        sys.exit(f'assets/ 커밋 {commit[:7]} 이 아직 GitHub에 푸시되지 않음. 푸시한 뒤 다시 빌드할 것.')
    base = f'https://cdn.jsdelivr.net/gh/{REPO}@{commit}/ssm2027/'
    rep = lambda m: f'src="{base}{m.group(1)}"'


def schedule_snapshot():
    req = urllib.request.Request(SCHEDULE_API, headers={'User-Agent': 'ssm-build'})
    lines = json.load(urllib.request.urlopen(req, timeout=30))['lines']
    keep = ('date', 'estimate', 'setupTime', 'setupBlock', 'setupBlockText', 'game', 'category', 'console')
    return [{**{k: l[k] for k in keep},
             'runners': [(r.get('profile') or {}).get('displayName') or r.get('runnerName') for r in l['runners']]}
            for l in lines]


def build(src, dst, extra=None):
    out = re.sub(pattern, rep, (ROOT / src).read_text())
    if extra:
        out = extra(out)
    (ROOT / dst).write_text(out)
    print(dst, len(out))


build('src.html', 'ssm-main-wix.html')
snap = json.dumps(schedule_snapshot(), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
build('schedule-src.html', 'ssm-schedule-wix.html',
      lambda s: s.replace('const SNAPSHOT = null; /*SNAPSHOT*/', f'const SNAPSHOT = {snap};'))
