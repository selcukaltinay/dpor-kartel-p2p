"""
DPoR denetim düğümü (delege) kartelleşmesi: P2P enerji piyasasında tekrarlı oyun modeli.

Çalıştırma:
    python3 dpor_cartel_model.py            # nihai bildiri (Zhao ve ark. 2024 kalibrasyonu)
    python3 dpor_cartel_model.py --uzun     # uzun sürüm / dergi taslağı (K = 5, omega = 0,5)
    python3 dpor_cartel_model.py --ek       # yalnızca ek analizler (Zhao piyasası, R_cn, r_th)

Yalnızca Python standart kütüphanesi kullanılır.
"""
import math, json, random, sys

# ---------------- Parametre setleri ----------------
# Nihai bildiri: Zhao ve ark. (2024) DPoR tasarımına kalibre edilmiş temel senaryo.
#   K = 6 denetim düğümü (makaledeki simülasyon), denetim düğümü itibarı
#   R = 0,18 R_cp + 0,05 R_bd + 0,08 R_cd + 0,70 R_cn  ->  nesnel pay omega = 0,30.
#   R_cn lojistik ceza ile tek dönemde ~0,95 düşer -> en hızlı rejim (L = 1), lam küçük seçilir.
P_NIHAI = dict(
    pg=0.30,      # şebeke perakende fiyatı (EUR/kWh); AB hane halkı ortalaması ~0,29 (Eurostat 2025)
    pf=0.06,      # feed-in (EUR/kWh); Almanya 40-100 kW çatı PV kısmi besleme ~0,056-0,068 (2025)
    N=45,         # dış (küçük) prosumer sayısı
    qO=2.0,       # dış oyuncu fazla enerjisi (kWh/tur)
    K=6,          # denetim düğümü (delege) sayısı
    QD=150.0,     # delegelerin toplam fazla enerjisi (kWh/tur)
    m_comp=0.02,  # tam rekabette marj; talep eğimi b bu değere göre kalibre edilir
    theta=0.30,   # kartelin hedeflediği genel sansür oranı (tespit sınırı)
    V=0.10,       # delegelik getirisi, işlem ücretleri (EUR/tur)
    S=4,          # kapı kapanışına kadar geçen blok (slot) sayısı
    rth=0.5,      # görevden alma eşiği (r0 = 1); Zhao ve ark. R_set = 0,9 kullanır, 0,5 muhafazakâr seçimdir
    omega=0.30,   # itibarda nesnel (sayaç verisine dayalı) bileşenin ağırlığı
    lam=0.05,     # itibar hafızası; 0,05 -> L = 1 (Zhao ve ark. ceza hızı)
    evidence_forced=False,  # True: teslimat kanıtı sansürlenemez (zorunlu dahil etme)
    hours=1500,   # yılda P2P fazlası olan işlem saati (varsayım)
    pool=50,      # aday havuzu büyüklüğü (Zhao ve ark. simülasyonu)
)

# Uzun sürüm (dergi taslağı) parametreleri
P_UZUN = dict(P_NIHAI, K=5, omega=0.5, lam=0.5)


def b_of(p):
    return (p['pg'] - p['pf'] - p['m_comp']) / (p['N'] * p['qO'] + p['QD'])


def margin(p, b, Q):
    return max(0.0, p['pg'] - p['pf'] - b * Q)


# ---------------- Kısmi kartel ve BFT ----------------
def need_seats(K, full_seats=None):
    """Kartelin kendi bloklarını dürüst oy olmadan kesinleştirmesi için gereken koltuk.
    Temel: tüm K düğümün (önerici dahil) üçte ikisi -> ceil(2K/3).
    Zhao ve ark. metnindeki 'diğer düğümlerin 2/3N-1'inden fazlası' okumasında K = 6 için 5."""
    return full_seats if full_seats else math.ceil(2 * K / 3)


def bft_class(k, K, full_seats=None):
    """Kartelin oy gücü: 'tam' (kendi bloklarını tek başına kesinleştirir), 'veto', 'zayıf'."""
    if k >= need_seats(K, full_seats): return 'tam'
    # Veto: kalan dürüst düğümler kesinleşme için gereken oy sayısına ulaşamaz (k > K - q)
    if k > K - need_seats(K, full_seats): return 'veto'
    return 'zayıf'


def censor_eff(k, K, S, theta, full_seats=None):
    """Etkin sansür. >= 2/3 kartel dürüst blokları onaylamayarak tam kontrol sağlar;
    aksi hâlde teklif S slotun tamamında kartel önericisine denk gelirse gecikir
    (önerici sırası kartel açısından rastgele; sabit sırada bu bir üst sınırdır)."""
    if k >= need_seats(K, full_seats):
        return theta
    return theta * (k / K) ** S


# ---------------- Aşama oyunu ----------------
def setup(p, b, k, th_eff):
    """k kartel üyesi; K-k dürüst delege fiyat alıcıdır ve tüm kapasitesini teklif eder."""
    qd = p['QD'] / p['K']
    if p.get('censor_all'):   # dürüst denetim düğümlerinin teklifleri de sansürlenebilir
        Q_fringe = (1 - th_eff) * (p['N'] * p['qO'] + (p['K'] - k) * qd)
    else:                     # temel: yalnız küçük üreticiler sansürlenir
        Q_fringe = (1 - th_eff) * p['N'] * p['qO'] + (p['K'] - k) * qd
    A = p['pg'] - p['pf'] - b * Q_fringe
    return qd, Q_fringe, A


def cartel(p, b, k, th_eff):
    qd, Qf, A = setup(p, b, k, th_eff)
    QK = max(0.0, min(A / (2 * b), k * qd))
    m = margin(p, b, Qf + QK)
    return dict(QK=QK, m=m, pi=m * QK / k, Q=Qf + QK)


def deviation(p, b, k, th_eff, QK):
    qd, Qf, A = setup(p, b, k, th_eff)
    Qm = QK * (k - 1) / k
    qi = max(0.0, min((A - b * Qm) / (2 * b), qd))
    return margin(p, b, Qf + Qm + qi) * qi


def cournot(p, b, k, th_eff=0.0):
    qd, Qf, A = setup(p, b, k, th_eff)
    q = [qd / 2] * k
    for _ in range(3000):
        for i in range(k):
            Qm = sum(q) - q[i]
            q[i] = max(0.0, min((A - b * Qm) / (2 * b), qd))
    m = margin(p, b, Qf + sum(q))
    return dict(Q=Qf + sum(q), m=m, pi=m * q[0])


def welfare(p, Q, m):
    price = p['pf'] + m
    CS = 0.5 * (p['pg'] - price) * Q
    PS = m * Q
    return CS, PS, CS + PS


# ---------------- İtibar dinamiği ----------------
def r_inf(p, k, K, S):
    """Sapanın uzun dönem itibarı. Cezayı sapan dışındaki k-1 sadık üye uygular:
    bunlar sapana s_peer = 0 verir, dürüst delegeler 1 verir. Sapanın teslimat kanıtını
    sansürleyebilmek için sadık üyelerin (k-1) üçte ikiyi tutması gerekir
    (evidence_forced=True ise kanıt sansürlenemez)."""
    rule = p.get('rcn_rule', 'oran')
    kl = k - 1                # sadık üyeler (cezalandıran koalisyon)
    if rule == 'esik':      # R_cn = 0 yalnızca sadık üyeler >= 2/3 ise
        peer = 0.0 if kl >= need_seats(K, p.get('full_seats')) else 1.0
    elif rule == 'nesnel':  # R_cn manipüle edilemez
        peer = 1.0
    else:                   # temel: kartel payı kadar düşük akran puanı
        peer = 1 - (k - 1) / (K - 1) if K > 1 else 1.0
    if p.get('evidence_forced'):
        cens_evidence = 0.0
    else:
        cens_evidence = 1.0 if kl >= need_seats(K, p.get('full_seats')) else (kl / K) ** S
    obj = 1 - cens_evidence
    return p['omega'] * obj + (1 - p['omega']) * peer


def L_expel(lam, rinf, rth):
    if rinf >= rth: return None  # itibar yoluyla dışlanamaz
    x = (rth - rinf) / (1 - rinf)
    return max(1, math.ceil(math.log(x) / math.log(lam)))


# ---------------- Eşikler ----------------
def solve_delta(gain):
    lo, hi = 1e-9, 0.9999999
    if gain(lo) >= 0: return 0.0
    if gain(hi) < 0: return 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if gain(mid) >= 0: hi = mid
        else: lo = mid
    return hi


def thresholds(p, k=None, lam=None, V=None, keep_censor_in_punish=False, targeted=True):
    b = b_of(p); K = p['K']; k = K if k is None else k
    lam = p['lam'] if lam is None else lam; V = p['V'] if V is None else V
    if k < 2: return dict(d0=None, dR=None, L=None)
    th = censor_eff(k, K, p['S'], p['theta'], p.get('full_seats'))
    c = cartel(p, b, k, th); piK = c['pi']
    piD = deviation(p, b, k, th, c['QK'])
    piN = cournot(p, b, k, th if keep_censor_in_punish else 0.0)['pi']
    if piD <= piK + 1e-12:
        return dict(d0=0.0, dR=0.0, L=None, piK=piK, piD=piD, piN=piN)
    d0 = (piD - piK) / (piD - piN)
    L = L_expel(lam, r_inf(p, k, K, p['S']), p['rth'])
    if L is None or not targeted:
        dR = d0  # dışlama yok ya da dışlanan bedavacı olur -> kartel Cournot cezasını kullanır
    else:
        # Görevden alınan üyenin sonraki kârı: 'sifir' (şebekeye p_f'den satar) ya da
        # 'cournot' (sıradan katılımcı olarak Cournot düzeyinde kazanmayı sürdürür, yalnızca V'yi kaybeder)
        piO = piN if p.get('piO_rule') == 'cournot' else 0.0
        def g(d):
            coop = (piK + V) / (1 - d)
            dev = piD + V + sum(d**t * (piN + V) for t in range(1, L + 1)) + d**(L + 1) * piO / (1 - d)
            return coop - dev
        dR = min(d0, solve_delta(g))
    return dict(d0=d0, dR=dR, L=L, piK=piK, piD=piD, piN=piN)


# ---------------- Seçim şeması ve sıralama kuralı ----------------
def control_prob(pool, K, c, full_seats=None):
    """Rastgele seçimde, c üyeli kartelin tam kontrol için gereken koltuğu kazanma olasılığı."""
    need = need_seats(K, full_seats)
    return sum(math.comb(c, j) * math.comb(pool - c, K - j)
               for j in range(need, min(c, K) + 1)) / math.comb(pool, K)


def ranking_threshold(Oc, Rc, pg):
    """Zhao ve ark. sıralaması O_s(1 - R_s). Bu eşiğin üstünde itibarı olan satıcı,
    teklifini şebeke fiyatına kadar yükseltse bile (O_c, R_c) rakibinin önünde kalır."""
    return 1 - Oc * (1 - Rc) / pg


# ---------------- Q-learning deneyi (Calvano ve ark. 2020 tarzı) ----------------
def qlearning(p, runs=10, iters=400000, seed=1):
    """K=2 delege, sansür yok; her ajan önceki tur eylem çiftini durum olarak görür."""
    pp = dict(p); pp['K'] = 2
    b = b_of(pp); qd = pp['QD'] / 2
    _, Qf, A = setup(pp, b, 2, 0.0)
    grid = [qd * i / 14 for i in range(15)]
    nA = len(grid)
    def profit(i, j):
        m = margin(pp, b, Qf + grid[i] + grid[j]); return m * grid[i], m * grid[j], m
    alpha, gamma, beta = 0.15, 0.95, 2e-5
    prices = []
    rng = random.Random(seed)
    for r in range(runs):
        Q1 = [[0.0] * nA for _ in range(nA * nA)]
        Q2 = [[0.0] * nA for _ in range(nA * nA)]
        for s in range(nA * nA):
            for a in range(nA):
                Q1[s][a] = sum(profit(a, j)[0] for j in range(nA)) / nA / (1 - gamma)
                Q2[s][a] = sum(profit(j, a)[1] for j in range(nA)) / nA / (1 - gamma)
        s = rng.randrange(nA * nA)
        tail = []
        for t in range(iters):
            eps = math.exp(-beta * t)
            a1 = rng.randrange(nA) if rng.random() < eps else max(range(nA), key=lambda a: Q1[s][a])
            a2 = rng.randrange(nA) if rng.random() < eps else max(range(nA), key=lambda a: Q2[s][a])
            u1, u2, m = profit(a1, a2)
            s2 = a1 * nA + a2
            Q1[s][a1] += alpha * (u1 + gamma * max(Q1[s2]) - Q1[s][a1])
            Q2[s][a2] += alpha * (u2 + gamma * max(Q2[s2]) - Q2[s][a2])
            s = s2
            if t >= iters - 1000: tail.append(pp['pf'] + m)
        prices.append(sum(tail) / len(tail))
    c = cartel(pp, b, 2, 0.0); n = cournot(pp, b, 2, 0.0)
    pc = pp['pf'] + c['m']; pn = pp['pf'] + n['m']
    deltas = [(x - pn) / (pc - pn) for x in prices]
    # Ayrık eylem kümesindeki (15 düzey) saf strateji Nash dengeleri: öğrenilen fiyat
    # sürekli Cournot'nun yanı sıra bu dengeyle de karşılaştırılır.
    nash = []
    for i in range(nA):
        for j in range(nA):
            u1, u2, mm = profit(i, j)
            if all(profit(x, j)[0] <= u1 + 1e-12 for x in range(nA)) and \
               all(profit(i, x)[1] <= u2 + 1e-12 for x in range(nA)):
                nash.append(dict(q1=grid[i], q2=grid[j], price=pp['pf'] + mm))
    return dict(prices=prices, p_cournot=pn, p_cartel=pc, grid_nash=nash,
                mean_price=sum(prices) / runs, mean_Delta=sum(deltas) / runs,
                min_Delta=min(deltas), max_Delta=max(deltas))


# ---------------- Zhao ve ark. piyasası: itibar ağırlıklı sıralama ----------------
def zhao_clearing(Ob, Db, Rb, Rs):
    """Eşleşen çiftin fiyatı. Zhao ve ark. (14)'ün açıklanan amacına göre: artığın
    itibarı yüksek tarafa max(R)/(Rb+Rs) oranında kalması. Satıcının payı Rs/(Rb+Rs)."""
    return Ob + Rs / (Rb + Rs) * (Db - Ob)


def zhao_market(p, OK, rng, censor=0.0, rule='zhao', RK=0.98, M=60, d=4.0, pricing=None):
    """Tek dönemlik sürekli çift açık artırma.
    Satıcılar: N dış prosumer (qO kWh, teklif U[0,07; 0,11], itibar U[0,6; 0,95])
    ve K kartel delegesi (QD/K kWh, ortak teklif OK, itibar RK).
    Alıcılar: M hane (d kWh, fiyat U[pf, pg], itibar U[0,6; 1]).
    rule='zhao': satıcı sırası O_s(1-R_s) artan, alıcı sırası D_b R_b azalan;
    rule='fiyat': klasik çift açık artırma (yalnız fiyat).
    pricing: None -> kurala göre (zhao: itibar paylı, fiyat: ara değer); 'orta': her zaman ara değer.
    censor: kartelin dış satıcı tekliflerinden blok dışında bıraktığı pay."""
    pf, pg = p['pf'], p['pg']
    sellers = []
    for i in range(p['N']):
        if rng.random() < censor: continue
        sellers.append(dict(O=rng.uniform(0.07, 0.11), R=rng.uniform(0.6, 0.95), q=p['qO'], cart=False))
    for j in range(p['K']):
        sellers.append(dict(O=OK, R=RK, q=p['QD'] / p['K'], cart=True))
    buyers = [dict(D=rng.uniform(pf, pg), R=rng.uniform(0.6, 1.0), q=d) for _ in range(M)]
    if rule == 'zhao':
        sellers.sort(key=lambda s: s['O'] * (1 - s['R'])); buyers.sort(key=lambda b: -b['D'] * b['R'])
    else:
        sellers.sort(key=lambda s: s['O']); buyers.sort(key=lambda b: -b['D'])
    first_is_cartel = sellers[0]['cart']
    cart_rev = 0.0; cart_q = 0.0; trade_q = 0.0; trade_val = 0.0; buyer_surplus = 0.0
    for s in sellers:
        for b in buyers:
            if s['q'] <= 1e-12: break
            if b['q'] <= 1e-12 or b['D'] <= s['O']: continue
            x = min(s['q'], b['q'])
            if pricing == 'orta' or (pricing is None and rule != 'zhao'):
                P = (s['O'] + b['D']) / 2
            else:
                P = zhao_clearing(s['O'], b['D'], b['R'], s['R'])
            s['q'] -= x; b['q'] -= x; trade_q += x; trade_val += P * x
            buyer_surplus += (pg - P) * x  # alıcı tasarrufu: şebekeden alım fiyatına göre
            if s['cart']: cart_rev += (P - pf) * x; cart_q += x
    return dict(first_is_cartel=first_is_cartel, cart_profit=cart_rev, cart_q=cart_q,
                avg_price=trade_val / trade_q if trade_q else float('nan'),
                trade_q=trade_q, buyer_saving=buyer_surplus)


def zhao_sim(p, draws=200, seed=7, rule='zhao', censor=0.0, pricing=None):
    """Kartelin ortak teklifini (OK) seçmesi: beklenen kartel kârını en çoklayan OK,
    ve dürüst ölçüt (OK = 0,08, dış satıcıların ortalaması civarı) ile karşılaştırma."""
    grid = [round(0.07 + 0.01 * i, 2) for i in range(0, 23)]  # 0,07 ... 0,29
    def avg(OK, cen):
        rng = random.Random(seed); acc = dict(cart_profit=0, avg_price=0, cart_q=0, buyer_saving=0, first=0)
        for _ in range(draws):
            r = zhao_market(p, OK, rng, censor=cen, rule=rule, pricing=pricing)
            acc['cart_profit'] += r['cart_profit']; acc['avg_price'] += r['avg_price']
            acc['cart_q'] += r['cart_q']; acc['buyer_saving'] += r['buyer_saving']; acc['first'] += r['first_is_cartel']
        return {k: v / draws for k, v in acc.items()}
    honest = avg(0.08, 0.0)
    curve = [(OK, avg(OK, censor)) for OK in grid]
    OKstar, best = max(curve, key=lambda t: t[1]['cart_profit'])
    return dict(rule=rule, censor=censor, pricing=pricing, honest=honest, OK_star=OKstar, best=best,
                curve=[dict(OK=o, **v) for o, v in curve])


# ---------------- R_cn ve r_th duyarlılığı; Zhao piyasası ----------------
def run_ek(p):
    """Hakem düzeltmeleri için ek analizler (madde 1 ve 3)."""
    out = {}
    out['zhao_market'] = dict(zhao=zhao_sim(p, rule='zhao', censor=0.0),
                              zhao_censor=zhao_sim(p, rule='zhao', censor=p['theta']),
                              price_only=zhao_sim(p, rule='fiyat', censor=0.0),
                              zhao_midprice=zhao_sim(p, rule='zhao', censor=0.0, pricing='orta'),
                              zhao_midprice_censor=zhao_sim(p, rule='zhao', censor=p['theta'], pricing='orta'))
    out['rcn_variants'] = []
    for rule in ['oran', 'esik', 'nesnel']:
        q = dict(p, rcn_rule=rule)
        for k in range(2, p['K'] + 1):
            t = thresholds(q, k=k)
            out['rcn_variants'].append(dict(rule=rule, k=k, rinf=r_inf(q, k, p['K'], p['S']),
                                            L=t['L'], d0=t['d0'], dR=t['dR'], hmax=1 - t['dR']))
    # Sansür kapsamı duyarlılığı: tüm kartel dışı satıcılar sansürlenebilir
    out['censor_all'] = []
    for k in range(2, p['K'] + 1):
        th = censor_eff(k, p['K'], p['S'], p['theta']); q = dict(p, censor_all=True); bb = b_of(q)
        c = cartel(q, bb, k, th); t = thresholds(q, k=k)
        out['censor_all'].append(dict(k=k, price=q['pf'] + c['m'], hmax=1 - t['dR']))
    # Zhao ve ark. kesinleşme kuralının harfiyen okunuşu: K = 6 için tam kontrol 5 koltuk
    q = dict(p, full_seats=5); bq = b_of(q)
    out['zhao_literal'] = dict(partial=[], control_prob=[])
    for k in range(2, p['K'] + 1):
        th = censor_eff(k, p['K'], p['S'], p['theta'], 5); c = cartel(q, bq, k, th); t = thresholds(q, k=k)
        out['zhao_literal']['partial'].append(dict(k=k, theta_eff=th, price=q['pf'] + c['m'],
                                                   rinf=r_inf(q, k, p['K'], p['S']), L=t['L'], hmax=1 - t['dR']))
    out['zhao_literal']['control_prob'] = [dict(cartel_size=c, prob=control_prob(p['pool'], p['K'], c, 5))
                                           for c in [5, 10, 15, 20]]
    out['piO_cournot'] = []
    for k in range(4, p['K'] + 1):
        t = thresholds(dict(p, piO_rule='cournot'), k=k)
        out['piO_cournot'].append(dict(k=k, d0=t['d0'], dR=t['dR'], hmax=1 - t['dR']))
    out['rth'] = []
    for rth in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.9]:
        for k in range(2, p['K'] + 1):
            t = thresholds(dict(p, rth=rth), k=k)
            out['rth'].append(dict(rth=rth, k=k, L=t['L'], dR=t['dR'], d0=t['d0'], hmax=1 - t['dR']))
    # Zhao ve ark. eşiği R_set = 0,9 ile R_cn varsayımları
    out['rth09_variants'] = []
    for rule in ['oran', 'esik', 'nesnel']:
        q = dict(p, rth=0.9, rcn_rule=rule)
        for k in range(2, p['K'] + 1):
            t = thresholds(q, k=k)
            out['rth09_variants'].append(dict(rule=rule, k=k, rinf=r_inf(q, k, p['K'], p['S']),
                                              L=t['L'], dR=t['dR'], hmax=1 - t['dR']))
    # R_set = 0,9'da görevden alınan üyenin itibarı yüksek kalabilir (0,86): Cournot kazancını korursa
    out['rth09_piO_cournot'] = []
    for k in range(2, p['K'] + 1):
        t = thresholds(dict(p, rth=0.9, piO_rule='cournot'), k=k)
        out['rth09_piO_cournot'].append(dict(k=k, d0=t['d0'], dR=t['dR'], hmax=1 - t['dR']))
    out['stochastic_expel'] = stochastic_expel(p)
    return out


def stochastic_expel(p):
    """(3) beklenen itibarı verir. c_e < 1 iken teslimat kanıtı her turda c_e olasılığıyla
    sansürlenir; o turun puanı s = (1 - omega)(K - k)/(K - 1) eşiğin altındaysa ve lambda küçükse
    itibar o turda eşiğin altına iner. Görevden alma geometrik dağılımlı bir gecikmeyle gerçekleşir."""
    K, S, V = p['K'], p['S'], p['V']; b = b_of(p); out = []
    for k in range(2, K + 1):
        kl = k - 1
        if kl >= need_seats(K, p.get('full_seats')): continue  # deterministik durum, temel analizde
        cp = (kl / K) ** S
        s_cens = (1 - p['omega']) * (K - k) / (K - 1)
        r_after = p['lam'] * r_inf(p, k, K, S) + (1 - p['lam']) * s_cens
        if r_after >= p['rth'] or cp <= 0: 
            out.append(dict(k=k, cp=cp, expel=False)); continue
        th = censor_eff(k, K, S, p['theta'])
        c = cartel(p, b, k, th); piK = c['pi']; piD = deviation(p, b, k, th, c['QK'])
        piN = cournot(p, b, k, 0.0)['pi']; d0 = (piD - piK) / (piD - piN)
        def g(d):
            x = d * (1 - cp)
            dev = piD + V + d * (piN + V) / (1 - x)  # görevden alındıktan sonra pi_E = 0
            return (piK + V) / (1 - d) - dev
        dR = min(d0, solve_delta(g))
        out.append(dict(k=k, cp=cp, expel=True, mean_delay=1 / cp, hmax0=1 - d0, hmax=1 - dR))
    return out


def run(p):
    b = b_of(p); K = p['K']; out = {'params': p, 'b': b}
    # 1) Fiyat ve refah (tam kartel)
    Qc = p['N'] * p['qO'] + p['QD']
    rows = [('Tam rekabet', Qc, margin(p, b, Qc))]
    n = cournot(p, b, K); rows.append(('Cournot, kartel yok', n['Q'], n['m']))
    c0 = cartel(p, b, K, 0.0); rows.append(('Kartel, sansürsüz', c0['Q'], c0['m']))
    c1 = cartel(p, b, K, p['theta']); rows.append(('Kartel + sansür', c1['Q'], c1['m']))
    out['welfare'] = [dict(name=r[0], Q=r[1], price=p['pf'] + r[2], CS=welfare(p, r[1], r[2])[0],
                           PS=welfare(p, r[1], r[2])[1], W=welfare(p, r[1], r[2])[2]) for r in rows]
    W0 = out['welfare'][0]; W3 = out['welfare'][3]
    out['annual'] = dict(dCS_hour=W0['CS'] - W3['CS'], dW_hour=W0['W'] - W3['W'],
                         dCS_year=(W0['CS'] - W3['CS']) * p['hours'], dW_year=(W0['W'] - W3['W']) * p['hours'])
    out['price_cap'] = dict(bound=(p['pg'] + p['pf']) / 2, cond_QD_min=(p['pg'] - p['pf']) / (2 * b),
                            price_full_censor=p['pf'] + cartel(p, b, K, 1.0)['m'])
    # 2) Kısmi kartel
    out['partial'] = []
    for k in range(2, K + 1):
        th = censor_eff(k, K, p['S'], p['theta']); c = cartel(p, b, k, th); t = thresholds(p, k=k)
        out['partial'].append(dict(k=k, bft=bft_class(k, K), theta_eff=th, price=p['pf'] + c['m'],
                                   rinf=r_inf(p, k, K, p['S']), L=t['L'], d0=t['d0'], dR=t['dR'],
                                   hmax=1 - t['dR']))
    # 3) İtibar hızı (lambda) taraması, tam kartel
    out['lambda'] = []
    for lam in [0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.98]:
        t = thresholds(p, lam=lam)
        out['lambda'].append(dict(lam=lam, L=t['L'], dR=t['dR'], d0=t['d0'],
                                  hmax_R=1 - t['dR'], hmax_0=1 - t['d0']))
    out['punish_with_censor'] = thresholds(p, keep_censor_in_punish=True)
    # 4) Karşı önlemler
    base = thresholds(p)
    cm = dict(base=base['dR'], base_d0=base['d0'])
    cm['evidence_forced_only'] = thresholds(dict(p, evidence_forced=True))['dR']
    cm['evidence_forced_objective_Rcn'] = thresholds(dict(p, evidence_forced=True, omega=1.0))['dR']
    cm['objective_only_evidence_censorable'] = thresholds(dict(p, omega=1.0))['dR']
    cm['V0'] = thresholds(p, V=0.0)['dR']
    cm['lam09'] = thresholds(p, lam=0.9)['dR']
    out['countermeasures'] = cm
    # 5) Rastgele seçimde kartelin üçte iki kontrolü
    out['control_prob'] = [dict(cartel_size=c, prob=control_prob(p['pool'], K, c)) for c in [5, 10, 15, 20]]
    # 6) Sıralama kuralı (Zhao ve ark.)
    out['ranking'] = dict(example=dict(Oc=0.10, Rc=0.80, threshold=ranking_threshold(0.10, 0.80, p['pg'])),
                          rank_A=0.20 * (1 - 0.95), rank_B=0.10 * (1 - 0.80))
    # 7) Optimal itibar hafızası (uzun sürümdeki örnek)
    d_def = (p['pg'] - (p['pf'] + margin(p, b, Qc))) * p['qO']
    dW = W0['W'] - W3['W']
    out['opt_lambda'] = dict(d_def=d_def, dW=dW, rows=[])
    lams = [round(0.05 * i, 2) for i in range(2, 20)] + [0.97, 0.98, 0.99]
    for hbar in [0.8, 1.0]:
        for eta in [0.05, 0.2, 0.5]:
            best = None
            for lam in lams:
                t = thresholds(p, lam=lam); hmax = 1 - t['dR']
                Pcart = min(1.0, hmax / hbar)
                Ldef = max(1, math.ceil(math.log(p['rth']) / math.log(lam)))
                cost = Pcart * dW + eta * d_def * Ldef
                if best is None or cost < best['cost'] - 1e-12:
                    best = dict(lam=lam, cost=cost, Pcart=Pcart, Ldef=Ldef)
            out['opt_lambda']['rows'].append(dict(hbar=hbar, eta=eta, best=best))
    # 8) Duyarlılık
    sens = []
    for name, key, vals in [('theta', 'theta', [0.1, 0.2, 0.3, 0.4, 0.5]),
                            ('m_comp', 'm_comp', [0.005, 0.01, 0.02, 0.04, 0.06]),
                            ('QD', 'QD', [60, 100, 150, 200, 250])]:
        for v in vals:
            q = dict(p); q[key] = v; bb = b_of(q)
            Qc2 = q['N'] * q['qO'] + q['QD']; mc = margin(q, bb, Qc2)
            c = cartel(q, bb, q['K'], q['theta'])
            w0 = welfare(q, Qc2, mc); w1 = welfare(q, c['Q'], c['m'])
            t = thresholds(q)
            sens.append(dict(param=name, value=v, dP=(c['m'] - mc) / (q['pf'] + mc),
                             dCS=(w1[0] - w0[0]) / w0[0], dW=(w1[2] - w0[2]) / w0[2], d0=t['d0'], dR=t['dR']))
    out['sensitivity'] = sens
    # 9) Q-learning
    out['qlearning'] = qlearning(p)
    # 10) Ek analizler (Zhao piyasası, R_cn ve r_th duyarlılığı)
    out['ek'] = run_ek(p)
    return out


if __name__ == '__main__':
    p = P_UZUN if '--uzun' in sys.argv else P_NIHAI
    if '--ek' in sys.argv:   # yalnızca ek analizler (Q-learning olmadan, hızlı)
        print(json.dumps(run_ek(p), indent=1, ensure_ascii=False, default=float))
    else:
        print(json.dumps(run(p), indent=1, ensure_ascii=False, default=float))
