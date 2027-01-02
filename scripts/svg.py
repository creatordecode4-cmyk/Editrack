"""Draw SVG artwork to transparent PNG files with Chromium: render({path: (width, height, svg_body)}, scale)."""
import subprocess, json, tempfile, os, base64
def render(items, scale=2):
    ff = "".join("@font-face{font-family:%s;src:url(data:font/ttf;base64,%s)}" % (n, base64.b64encode(open(p, "rb").read()).decode()) for n, p in (("Anton", "assets/fonts/Anton-Regular.ttf"), ("Bangers", "assets/fonts/Bangers-Regular.ttf")))
    jobs = [dict(path=os.path.abspath(p), w=w, h=h, html="<style>%s*{margin:0;padding:0}body{background:transparent}</style><svg xmlns='http://www.w3.org/2000/svg' width='%d' height='%d'>%s</svg>" % (ff, w, h, b)) for p, (w, h, b) in items.items()]
    with tempfile.TemporaryDirectory() as d:
        open(d + "/j.json", "w").write(json.dumps(jobs)); open(d + "/r.cjs", "w").write("""const {chromium}=require('playwright');const J=JSON.parse(require('fs').readFileSync(process.argv[2]));(async()=>{const b=await chromium.launch();const c=await b.newContext({deviceScaleFactor:%g});const p=await c.newPage();
for(const j of J){await p.setViewportSize({width:j.w,height:j.h});await p.setContent(j.html);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:j.path,omitBackground:true});}await b.close();})()""" % scale)
        subprocess.run(["node", d + "/r.cjs", d + "/j.json"], check=True)
