"""Local-time effect: teams play worse in their local morning (7–11h) and better in the evening (18–24h).
Backtest 2023–26 (team-maps, actual − model-expected map win rate): morning −4.5 pp (95% CI −8.8…−0.3, n=412),
afternoon −1.7 pp, evening +2.0 pp, night (0–6) +6.7 pp (n=71, noisy). Applied as a logit shift
LOCAL_BETA × (f(team A) − f(team B)) on every map, f = −1 morning, +1 evening, 0 otherwise.
UTC offsets: main population zone, November (southern-hemisphere DST applied)."""
TZ = {'United States': -6, 'Canada': -5, 'Mexico': -6, 'Brazil': -3, 'Argentina': -3, 'Chile': -3, 'Uruguay': -3,
      'Paraguay': -3, 'Peru': -5, 'Colombia': -5, 'Ecuador': -5, 'Venezuela': -4, 'Panama': -5, 'Costa Rica': -6,
      'Guatemala': -6, 'Dominican Republic': -4, 'Puerto Rico': -4, 'United Kingdom': 0, 'Ireland': 0, 'Portugal': 0,
      'Iceland': 0, 'France': 1, 'Germany': 1, 'Spain': 1, 'Italy': 1, 'Netherlands': 1, 'Belgium': 1, 'Austria': 1,
      'Switzerland': 1, 'Poland': 1, 'Czechia': 1, 'Czech Republic': 1, 'Slovakia': 1, 'Hungary': 1, 'Croatia': 1,
      'Slovenia': 1, 'Serbia': 1, 'Denmark': 1, 'Norway': 1, 'Sweden': 1, 'Malta': 1, 'North Macedonia': 1,
      'Luxembourg': 1, 'Finland': 2, 'Estonia': 2, 'Latvia': 2, 'Lithuania': 2, 'Ukraine': 2, 'Romania': 2,
      'Bulgaria': 2, 'Greece': 2, 'Moldova': 2, 'Cyprus': 2, 'Israel': 2, 'South Africa': 2, 'Egypt': 2,
      'Russian Federation': 3, 'Belarus': 3, 'Türkiye': 3, 'Turkey': 3, 'Saudi Arabia': 3, 'Qatar': 3, 'Kuwait': 3,
      'United Arab Emirates': 4, 'Georgia': 4, 'Kazakhstan': 5, 'Uzbekistan': 5, 'Pakistan': 5, 'India': 5.5,
      'Thailand': 7, 'Vietnam': 7, 'Indonesia': 7, 'Cambodia': 7, 'China': 8, 'Hong Kong': 8, 'Macau': 8, 'Taiwan': 8,
      'Singapore': 8, 'Malaysia': 8, 'Philippines': 8, 'Mongolia': 8, 'Brunei': 8, 'Japan': 9, 'South Korea': 9,
      'Australia': 11, 'New Zealand': 13}


def local_hour(team, utc_dt):
    return (utc_dt.hour + utc_dt.minute / 60 + TZ.get(team, 0)) % 24


def f(team, utc_dt):
    if team not in TZ:
        return 0
    h = local_hour(team, utc_dt)
    return -1 if 7 <= h < 12 else (1 if h >= 18 else 0)
