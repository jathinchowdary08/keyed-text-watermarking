"""Milestone 1 HMAC-SHA256 word watermark detector.

Rules: Unicode NFKC; casefold; regex for Unicode word characters excluding '_',
with internal ASCII or curly apostrophes allowed; hyphens and punctuation separate
words; digits count as words. Repeated occurrences count; exact score>threshold.
"""
import hmac
import re
import unicodedata
from collections import Counter
from typing import Dict

TOKEN_RE = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)

def normalize_text(text: str) -> str:
    if not isinstance(text,str): raise TypeError('Text must be a string')
    return unicodedata.normalize('NFKC', text)

def tokens(text: str) -> list[str]:
    return [m.group().casefold() for m in TOKEN_RE.finditer(normalize_text(text))]

def word_color(normalized_word: str, key: bytes) -> int:
    if len(key)!=32: raise ValueError('Key must contain exactly 32 bytes')
    return hmac.digest(key,normalized_word.encode('utf-8'),'sha256')[-1]&1

def score(text: str, key: bytes, threshold:float) -> Dict:
    if not 0 <= threshold < 1:raise ValueError('Threshold must be >=0 and <1')
    ts=tokens(text)
    if not ts:raise ValueError('NO_WORDS: text has zero normalized word occurrences')
    colors={w:word_color(w,key) for w in set(ts)}
    n_green=sum(colors[w] for w in ts)
    fraction=n_green/len(ts)
    return {'green_occurrences':n_green,'word_occurrences':len(ts),
        'distinct_normalized_words':len(colors),'green_fraction':fraction,
        'flagged':fraction>threshold}

if __name__ == '__main__':
    import argparse, pathlib, json
    ap=argparse.ArgumentParser()
    ap.add_argument('--key-file',default='secrets/key.hex')
    ap.add_argument('--threshold',type=float,default=0.65,help='Locked Milestone 1 threshold is 0.65 (results/fixed_settings.json)')
    ap.add_argument('--text',help='Text to score; otherwise use --input')
    ap.add_argument('--input',help='UTF-8 file to score')
    args=ap.parse_args()
    if not args.text and not args.input:ap.error('Provide --text or --input')
    key=bytes.fromhex(pathlib.Path(args.key_file).read_text().strip())
    print(json.dumps(score(args.text if args.text else pathlib.Path(args.input).read_text(encoding='utf8'),key,args.threshold),indent=2))
