# -*- coding: utf-8 -*-
"""Generate a synthetic website access log (Apache combined + uid=) for lab5."""
import random
from datetime import datetime, timedelta

random.seed(20261228)

N_LINES = 30000
N_USERS = 800
DAYS = 7
START = datetime(2026, 12, 15, 0, 0, 0)

CATS = {
    'phone': ['/product/100%d' % i for i in range(1, 10)] + ['/product/1010'],
    'laptop': ['/product/10%d' % i for i in range(11, 20)] + ['/product/1020'],
    'appliance': ['/product/102%d' % i for i in range(1, 10)] + ['/product/1030'],
    'clothes': ['/product/103%d' % i for i in range(1, 10)] + ['/product/1040'],
    'food': ['/product/104%d' % i for i in range(1, 10)] + ['/product/1050'],
}
CAT_NAMES = list(CATS.keys())
# hot (bestseller) products: 2 per category, recommended to everyone
HOT = [CATS[c][0] for c in CAT_NAMES] + [CATS[c][1] for c in CAT_NAMES]

COMMON_PAGES = [
    ('/home', 14), ('/search', 8), ('/cart', 5), ('/login', 3), ('/order', 2),
    ('/pay', 2), ('/checkout', 2), ('/news', 2), ('/help', 1), ('/about', 1),
]
BAD_PAGES = ['/old/2023/sale', '/product/9999', '/admin/login']

UAS = {
    'browser': [
        # (browser, os, weight, ua)
        ('Chrome', 'Windows', 30, 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'),
        ('Chrome', 'Android', 20, 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'),
        ('Safari', 'iOS', 14, 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1'),
        ('Safari', 'macOS', 5, 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15'),
        ('Firefox', 'Windows', 8, 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0'),
        ('Firefox', 'Linux', 3, 'Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0'),
        ('Edge', 'Windows', 12, 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'),
        ('Opera', 'Windows', 4, 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 OPR/105.0.0.0'),
        ('IE', 'Windows', 2, 'Mozilla/5.0 (compatible; MSIE 10.0; Windows NT 6.1; Trident/6.0)'),
    ],
}
HOUR_W = [1, 1, 1, 1, 1, 2, 3, 5, 7, 11, 13, 12, 9, 8, 9, 11, 10, 8, 8, 10, 13, 12, 9, 5]
DAY_W = [0.9, 1.0, 0.95, 1.0, 1.1, 1.25, 1.1]

users = []
for u in range(1, N_USERS + 1):
    uid = 'u%04d' % u
    ip = '202.194.%d.%d' % (10 + (u - 1) // 200, 1 + (u - 1) % 200)
    a, b = random.sample(CAT_NAMES, 2)
    drift = random.random() < 0.85
    switch_day = random.randint(2, 4) if drift else 99
    activity = min(8.0, random.paretovariate(1.7))
    prof1 = random.choices(range(len(UAS['browser'])), weights=[x[2] for x in UAS['browser']])[0]
    prof2 = prof1
    if random.random() < 0.2:
        prof2 = random.choices(range(len(UAS['browser'])), weights=[x[2] for x in UAS['browser']])[0]
    users.append({'uid': uid, 'ip': ip, 'a': a, 'b': b, 'switch': switch_day,
                  'act': activity, 'prof': (prof1, prof2)})

user_w = [u['act'] for u in users]


def pick_product(user, day):
    if random.random() < 0.35:
        return random.choice(HOT)
    if day < user['switch']:
        p1, p2 = user['a'], user['b']
    else:
        p1, p2 = user['b'], user['a']
    r = random.random()
    if r < 0.72:
        cat = p1
    elif r < 0.92:
        cat = p2
    else:
        cat = random.choice([c for c in CAT_NAMES if c not in (p1, p2)])
    items = CATS[cat]
    # within category, first 3 items are hotter than the rest
    wts = [3, 3, 2] + [1] * (len(items) - 3)
    return random.choices(items, weights=wts)[0]


def pick_page(user, day):
    if random.random() < 0.60:
        return pick_product(user, day)
    names = [p[0] for p in COMMON_PAGES]
    wts = [p[1] for p in COMMON_PAGES]
    return random.choices(names, weights=wts)[0]


COMMON_TOTAL = sum(w for _, w in COMMON_PAGES)

rows = []
for _ in range(N_LINES):
    user = random.choices(users, weights=user_w)[0]
    day = random.choices(range(DAYS), weights=DAY_W)[0]
    hour = random.choices(range(24), weights=HOUR_W)[0]
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    dt = START + timedelta(days=day, hours=hour, minutes=minute, seconds=second)
    url = pick_page(user, day)
    r = random.random()
    if r < 0.92:
        status, size = 200, random.randint(1200, 48000)
        method = 'POST' if url in ('/login', '/cart', '/checkout', '/pay') and random.random() < 0.5 else 'GET'
    elif r < 0.96:
        status, size, method = 304, 0, 'GET'
    elif r < 0.985:
        status, size, method = 404, random.randint(120, 600), 'GET'
        if random.random() < 0.6:
            url = random.choice(BAD_PAGES)
    elif r < 0.994:
        status, size, method = 500, random.randint(200, 800), 'GET' if random.random() < 0.5 else 'POST'
    elif r < 0.998:
        status, size, method = 403, 180, 'GET'
    else:
        status, size, method = 301, 0, 'GET'
    pidx = user['prof'][0] if random.random() < 0.9 else user['prof'][1]
    ua = UAS['browser'][pidx][3]
    ref = 'http://www.shop.com/' if random.random() < 0.55 else '-'
    ts = dt.strftime('%d/%b/%Y:%H:%M:%S +0800')
    rows.append((dt, '%s - - [%s] "%s %s HTTP/1.1" %d %d "%s" "%s" uid=%s' % (
        user['ip'], ts, method, url, status, size, ref, ua, user['uid'])))

rows.sort(key=lambda x: x[0])
out = 'C:\\Share\\lab5\\access.log'
with open(out, 'w', encoding='utf-8') as f:
    for _, line in rows:
        f.write(line + '\n')
print('generated', len(rows), 'lines ->', out)