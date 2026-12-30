"""Conservatively classify Form 4 rows from the issuer's original SEC filing."""
import re
import time
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

PLAN = re.compile(r'10b5\s*[-–−]?\s*1', re.I)
NON_DISCRETIONARY = re.compile(
    r'(withheld|withholding|sell.to.cover|sold to cover|sold to satisfy|'
    r'automatic(?:ally)?\s+(?:sale|purchase|reinvest)|dividend reinvestment|'
    r'mandatory\s+(?:sale|purchase)|tax obligations|tax withholding)', re.I)
OTHER_PLAN = re.compile(r'(pre.arranged|pre.established|trading plan|investment plan|'
                        r'automatic|pursuant to an? agreement)', re.I)

def xml_url(url):
    """Finviz links to the SEC stylesheet view; request the actual XML instead."""
    if not isinstance(url, str):
        return None
    p = urlsplit(url)
    if p.scheme != 'https' or p.netloc != 'www.sec.gov' or p.query or p.fragment:
        return None
    m = re.fullmatch(r'/Archives/edgar/data/(\d+)/(\d{18})/(?:xsl[^/]+/)?([\w.-]+\.xml)', p.path, re.I)
    if m is None:
        return None
    return f'https://www.sec.gov/Archives/edgar/data/{m[1]}/{m[2]}/{m[3]}'

def intent(xml, symbol, row):
    """Return planned, non_discretionary, open_market, or unknown.

    A positive filing checkbox need not apply to every transaction. Require a
    date, side, quantity (single row or full same-day sum), and linked note
    match before assigning a planned label. Only the explicitly unchecked
    checkbox and uncomplicated P/S rows qualify for the non-plan signal.
    Open-market classification is not proof of the insider's motivation.
    """
    try:
        doc = ET.fromstring(xml)
        if doc.tag != 'ownershipDocument' or doc.findtext('documentType') != '4':
            return 'unknown'
        if (doc.findtext('issuer/issuerTradingSymbol') or '').upper().replace('-', '.') != symbol.upper().replace('-', '.'):
            return 'unknown'
        day, side, quantity = row[:3]
        target = Decimal(str(quantity).replace(',', ''))
        if not target.is_finite() or target <= 0:
            return 'unknown'
        expected = {'Buy': ('P', 'A'), 'Sale': ('S', 'D')}.get(side)
        if not expected:
            return 'unknown'
        flag = (doc.findtext('aff10b5One') or '').strip().lower()
        footnotes = {n.get('id'): ''.join(n.itertext()) for n in doc.findall('footnotes/footnote')}
        candidates = []
        for t in doc.findall('nonDerivativeTable/nonDerivativeTransaction'):
            if (t.findtext('transactionDate/value'), t.findtext('transactionCoding/transactionCode'),
                t.findtext('transactionAmounts/transactionAcquiredDisposedCode/value')) != (day, *expected):
                continue
            n = Decimal(t.findtext('transactionAmounts/transactionShares/value'))
            if not n.is_finite() or n <= 0:
                return 'unknown'
            linked = [footnotes.get(f.get('id')) for f in t.iter('footnoteId')]
            if any(x is None for x in linked):
                status = 'unknown'
            else:
                notes = ' '.join(linked)
                if PLAN.search(notes):
                    # Referenced text must affirm a plan, not deny one.
                    status = 'planned' if flag in ('1', 'true') and not re.search(r'\bnot\b|\bno\b|\boutside\b', notes, re.I) else 'unknown'
                elif NON_DISCRETIONARY.search(notes):
                    status = 'non_discretionary'
                elif (flag in ('0', 'false') and not OTHER_PLAN.search(notes)
                      and t.findtext('transactionCoding/equitySwapInvolved') in ('0', 'false')):
                    status = 'open_market'
                else:
                    status = 'unknown'
            candidates.append((n, status))
        single = [s for n, s in candidates if n == target]
        # An aggregation can have the same quantity as one row only when
        # there are no other positive quantities. Mixed plausible matches
        # never receive a directional signal.
        relevant = single or ([s for _, s in candidates] if sum(n for n, _ in candidates) == target else [])
        return relevant[0] if relevant and len(set(relevant)) == 1 else 'unknown'
    except (ET.ParseError, InvalidOperation, ValueError, TypeError, AttributeError):
        return 'unknown'

def qualify(data, reader, priority=(), limit=120, pause=lambda: None, seconds=120):
    """Reuse verified classifications; bound SEC requests and fail neutral."""
    ordered = list(dict.fromkeys([*priority, *sorted(data)]))
    cache = {}
    deadline = time.monotonic() + seconds
    for symbol in ordered:
        if not symbol or not symbol[0].isalpha():
            continue
        rows = data.get(symbol, {}).get('trades', [])
        merged = {}
        for a in rows:
            if not isinstance(a, list) or len(a) < 4:
                continue
            key = tuple(a[:4])
            old = merged.get(key)
            if old is None or (len(a) >= 6 and a[5] != 'unknown' and (len(old) < 6 or old[5] == 'unknown')):
                merged[key] = a
        for key, a in merged.items():
            if len(a) >= 6 and a[5] in ('planned', 'non_discretionary', 'open_market'):
                continue
            url = xml_url(a[3])
            if url and url not in cache and len(cache) < limit and time.monotonic() < deadline:
                try:
                    cache[url] = reader(url)
                except Exception:
                    cache[url] = None
                pause()
            source = cache.get(url)
            if source:
                result = intent(source, symbol, a)
                merged[key] = [*a[:4], a[4] if len(a) >= 5 else '', result]
        if rows:
            data[symbol]['trades'] = list(merged.values())
    return len(cache)
