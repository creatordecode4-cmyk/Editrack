"""Claims rules for every spoken line (the same rules as the on-screen copy)."""
import re

BANNED = ['zero sugar', 'no sugar', 'high fibre', 'high fiber', 'healthy', 'gut friendly', 'gut-friendly', 'natural',
          'vitamin', 'immunity', 'immune', 'digestion', 'digestive', 'heals', 'real grape juice', 'real fruit', 'detox']


def check(cfg):
    for ln in cfg['lines']:
        low = ln['text'].lower()
        for b in BANNED:
            if b in low:
                raise SystemExit('voice-over line %s uses banned wording "%s"' % (ln['id'], b))
        if len(re.findall(r"india'?s first", low)) != len(re.findall(r"india's first prebiotic soda", low)):
            raise SystemExit('the on-pack line may only be read word for word (%s)' % ln['id'])
