"""Create a fully self-contained HTML from the current frontend."""
from pathlib import Path
root=Path(__file__).resolve().parent
html=(root/'templates/index.html').read_text(encoding='utf-8')
html=html.replace('<link rel="stylesheet" href="/static/css/style.css">','<style>\n'+(root/'static/css/style.css').read_text(encoding='utf-8')+'\n</style>')
for name in ('demo','dashboard'):
    html=html.replace(f'<script defer src="/static/js/{name}.js"></script>','')
    html=html.replace('</body>','<script>\n'+(root/f'static/js/{name}.js').read_text(encoding='utf-8').replace('</script','<\\/script')+'\n</script>\n</body>')
(root/'Vigia-da-Mare-Demonstracao.html').write_text(html,encoding='utf-8')
