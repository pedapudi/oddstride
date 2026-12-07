"""JLCPCB catalog lookups (read-only, order-free): detail by LCSC code, or keyword search."""
import csv, json, os, sys, urllib.request
ROOT = 'https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood'
DETAIL = 'https://jlcpcb.com/api/overseas-pcb-order/v1/smtComponentShopCart/getComponentDetail?componentCode='
H = {'User-Agent':'Mozilla/5.0','Accept':'application/json','Content-Type':'application/json'}
def get(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, headers=H, data=data), timeout=20) as r:
        return json.load(r)
def detail(code):
    p = get(DETAIL+code)['data'] or {}
    return {k: p.get(k) for k in ('componentCode','componentModelEn','componentLibraryType','preferredComponentFlag','stockCount','describe','componentSpecificationEn','dataManualUrl')}
def search(kw, n=30, minstock=1):
    r = get(ROOT+'/selectSmtComponentList/v2', dict(keyword=kw, currentPage=1, pageSize=n, presaleType='stock', searchType=2,
        componentLibraryType=None, componentAttributeList=[], componentBrandList=[], componentSpecificationList=[], paramList=[],
        searchSource='search', stockFlag=True, startStockNumber=minstock))
    return [{k: p.get(k) for k in ('componentCode','componentModelEn','componentLibraryType','preferredComponentFlag','stockCount','componentSpecificationEn','describe')} for p in (r['data']['componentPageInfo']['list'] or [])]
ALTERNATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'PARTS-ALTERNATIVES.csv')
def alternates(path=ALTERNATES):
    """{(board, primary LCSC): [alternate]} from PARTS-ALTERNATIVES.csv; each alternate has lcsc, mpn, class, check, drop_in.
    drop_in yes: same land and function, no re-analysis. no: the check must be done first. unfit: needs a board change or fails a requirement."""
    out = {}
    for r in csv.DictReader(open(path, newline='', encoding='utf-8')):
        alts = [{k: r[f'{a}_{k}'] for k in ('lcsc', 'mpn', 'class', 'check', 'drop_in')} for a in ('alt1', 'alt2')]
        for b in r['board'].split(';'): out[(b, r['current_lcsc'])] = [a for a in alts if a['lcsc'] and a['lcsc'] != r['current_lcsc']]
    return out
if __name__ == '__main__':
    mode, *args = sys.argv[1:]
    out = {a: (detail(a) if mode == 'detail' else search(a)) for a in args}
    print(json.dumps(out, indent=1, ensure_ascii=False))
