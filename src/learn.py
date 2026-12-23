"""Press-to-learn helpers for the optional 'Ajustar' flow."""

def next_press(prev,now):
    new=sorted(set(now)-set(prev))
    return new[0] if new else None

def apply(profile,xbox,hw):
    """Bind physical button `hw` to `xbox` ('A'..'R3', 'LT', 'RT'); one function per physical button."""
    p={**profile,'buttons':{k:v for k,v in profile['buttons'].items() if k!=hw and v!=xbox}}
    for k in('lt','rt'):
        if p.get(k)==('button',hw) or k.upper()==xbox:p[k]=None
    if xbox in('LT','RT'):p[xbox.lower()]=('button',hw)
    else:p['buttons'][hw]=xbox
    return p
