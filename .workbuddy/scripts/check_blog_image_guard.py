#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Anti-regression guard (v1.1):
- no SVG in og:image / twitter:image / schema.image / blog listing thumbnails
- no duplicate thumbnails across blog listing entries (user rule 2026-12-04)
Run before every blog publish. Exit 0=PASS, 1=FAIL. Read-only, never modifies files.
Usage: python check_blog_image_guard.py [--repo G:/KMAutopart/kinp-publish]
"""
import os, re, sys, glob, argparse, collections

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default='G:/KMAutopart/kinp-publish')
    a = ap.parse_args()
    root = a.repo
    fails = []
    scanned = 0

    patterns = [
        ('og:image',      re.compile(r'<meta[^>]*property="og:image"[^>]*content="([^"]*)"')),
        ('og:image-alt',  re.compile(r'<meta[^>]*content="([^"]*)"[^>]*property="og:image"')),
        ('twitter:image', re.compile(r'<meta[^>]*name="twitter:image"[^>]*content="([^"]*)"')),
        ('schema.image',  re.compile(r'"image"\s*:\s*"([^"]*)"')),
        ('img-src',       re.compile(r'<img[^>]+src="([^"]*)"')),
    ]
    # 只扫博客相关 + 首页/列表页（正文允许 SVG 信息图？规范 v1.0 禁 og SVG；正文 SVG 允许但需占比达标）
    targets = glob.glob(root + '/blog/**/*.html', recursive=True) + [root + '/index.html']

    for p in targets:
        if not os.path.isfile(p):
            continue
        scanned += 1
        s = open(p, encoding='utf-8', errors='ignore').read()
        rel = p.replace(root, '').replace('\\', '/')
        for name, pat in patterns:
            for m in pat.finditer(s):
                url = m.group(1)
                if name == 'img-src':
                    # 正文 img 允许 SVG（A档占比另有检查），此处只查 logo 之外的 svg 作封面
                    if url.endswith('.svg') and 'logo' not in url.lower() and 'blog' in rel:
                        # 列表页缩略图不允许 SVG
                        if rel.endswith('/blog/index.html'):
                            fails.append((rel, name, url))
                    continue
                if url.endswith('.svg'):
                    fails.append((rel, name, url))

    # ---- duplicate thumbnail check on /blog/ listing (user rule 2026-12-04) ----
    dup_fails = []
    listing = root + '/blog/index.html'
    if os.path.isfile(listing):
        ls = open(listing, encoding='utf-8', errors='ignore').read()
        items = re.findall(r'<article class="blog-item"><a class="thumb" href="([^"]+)"><img src="([^"]+)"', ls)
        cnt = collections.Counter(u for _, u in items)
        for url, n in cnt.items():
            if n > 1:
                slugs = [h.split('/')[-2] for h, u in items if u == url]
                dup_fails.append((url, n, slugs))
        # also check BlogPosting schema.image duplicates
        m = re.search(r'"blogPost":\s*\[(.*?)\]\}', ls, re.S)
        if m:
            simgs = re.findall(r'"image":"([^"]+)"', m.group(1))
            sc = collections.Counter(simgs)
            for url, n in sc.items():
                if n > 1:
                    dup_fails.append(('schema.image:'+url, n, []))

    print(f'Scanned {scanned} pages | SVG-in-meta/thumbnail violations: {len(fails)} | duplicate thumbnails: {len(dup_fails)}')
    for f in fails[:30]:
        print('  FAIL-SVG', f[0], f[1], f[2][-60:])
    for url, n, slugs in dup_fails:
        print('  FAIL-DUP', n, 'posts share', url[-50:], slugs)
    if fails or dup_fails:
        print('GUARD FAIL - SVG in share image OR duplicate blog thumbnails')
        sys.exit(1)
    print('GUARD PASS - no SVG in og/twitter/schema/thumbnails and no duplicate blog thumbnails')
    sys.exit(0)

if __name__ == '__main__':
    main()
