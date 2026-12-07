"""Generates data/teams.json, data/teams.seed.json, and data/scouting.txt.

Stdlib only. Fixed random seed, so output is reproducible. Run with:
    python backend/scripts/generate_league.py

All 32 teams (including "Your Team", Saskatoon, Quebec, and Hartford) are generated
by the same pipeline. The 4 "special" teams get their roster shape guaranteed by
targeted post-generation swaps/adjustments rather than hand-authored stats, so they
still fit their roles (see gen_your_team_roster and apply_special_team_guarantees)
even though every run can reshuffle names/ages/ratings for everyone else.
"""
import json
import random
from pathlib import Path

SEED = 42
CAP = 40.0
USER = "Your Team"

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

PERSONAS = ["rebuilder", "contender", "egomaniac", "balanced", "cap_strapped", "analytics"]

ORDINAL = {1: "1st", 2: "2nd", 3: "3rd", 4: "4th", 5: "5th", 6: "6th", 7: "7th"}
PICK_YEARS = range(2027, 2031)
PICK_ROUNDS = range(1, 8)

TEMPLATE_POSITIONS = ["G", "D", "D", "D", "C", "C", "LW", "RW"]

# (lo, hi, league-wide weight) - weighted like a real NHL league's age curve
AGE_BUCKETS = [
    (18, 19, 0.03),
    (20, 23, 0.22),
    (24, 29, 0.40),
    (30, 34, 0.25),
    (35, 39, 0.09),
    (40, 45, 0.01),
]
MAX_VETERANS_LEAGUEWIDE = 4

# EA NHL 27-style rating-by-age ranges (used both to sample base ratings and to
# normalize where a rating falls within its age band for potential/cap_hit scaling)
RATING_RANGE_BY_BUCKET = {
    (18, 19): (60, 76),
    (20, 23): (64, 88),
    (24, 29): (70, 99),
    (30, 34): (68, 94),
    (35, 39): (64, 88),
    (40, 45): (60, 78),
}

# Beta(a, b) shape per age band, tuned so the dominant 24-29 "prime" band (40% of
# the league) carries most of the 85+ mass, matching "the league's best players
# live here" / "every 95+ player is in this band".
RATING_BETA_PARAMS = {
    (18, 19): (3, 4),
    (20, 23): (5, 4),
    (24, 29): (4, 3),
    (30, 34): (5, 4),
    (35, 39): (3, 4),
    (40, 45): (3, 5),
}

MIN_RATING = 60
MAX_RATING = 99
NUM_SUPERSTARS = 5  # rated 95-97, within the league-wide 4-6 target
NUM_SUPERSTAR_D = 1  # of the 5, how many are defensemen (spec: 1-2)
POTENTIAL_97_MIN = 3
POTENTIAL_97_MAX = 5

# age-exact potential growth bands: (lo, hi, min_growth, max_growth)
POTENTIAL_GROWTH_BANDS = [
    (18, 19, 8, 20),
    (20, 21, 5, 15),
    (22, 23, 3, 10),
    (24, 25, 1, 6),
    (26, 27, 0, 3),
    (28, 29, 0, 1),
]

# (lo, hi, cap_lo, cap_hi, mode) - mode "scaled" ties cap_hit to rating within the band,
# "flat" and "overpaid" sample independently of rating (entry-level deals / term-overpays)
CAP_HIT_BANDS = [
    (18, 21, 0.9, 2.5, "flat"),
    (22, 25, 1.5, 6.0, "scaled"),
    (26, 33, 2.0, 9.0, "scaled"),
    (34, 39, 1.0, 6.5, "overpaid"),
    (40, 45, 0.8, 2.0, "flat"),
]

# per-persona multiplier on each AGE_BUCKETS weight, in the same order
PERSONA_AGE_BIAS = {
    "rebuilder":    [3.0, 2.2, 1.0, 0.3, 0.1, 0.02],
    "contender":    [0.3, 0.6, 1.3, 1.6, 1.0, 0.3],
    "cap_strapped": [0.3, 0.7, 1.3, 1.5, 1.0, 0.3],
    "analytics":    [0.5, 1.0, 1.6, 1.1, 0.5, 0.1],
    "egomaniac":    [0.5, 0.8, 1.0, 1.3, 1.3, 0.3],
    "balanced":     [1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
}

NEW_TEAM_NAMES = [
    "Ashcombe", "Blackmoor", "Cresthaven", "Dunridge", "Emberton", "Fallowmere",
    "Graywick", "Hollowford", "Ironvale", "Juniper Bay", "Kestrel", "Larkmoor",
    "Millbrook", "Northfell", "Oakshade", "Pinehollow", "Queensmere", "Ridgeport",
    "Stillwater", "Thornbury", "Umberlake", "Vaelstrom", "Westmarch", "Ashford",
    "Brinewood", "Coldharbor", "Duskwood", "Everfrost",
]

FIRST_NAMES = [
    "Aaron", "Brody", "Caleb", "Dawson", "Elias", "Felix", "Gavin", "Hugo", "Isaiah", "Jasper",
    "Kieran", "Lucas", "Mason", "Nolan", "Oscar", "Pierre", "Quinn", "Rhys", "Soren", "Tobias",
    "Uri", "Viktor", "Wyatt", "Xavier", "Yusuf", "Zane", "Aldo", "Bastian", "Cormac", "Dante",
    "Emil", "Finn", "Gideon", "Henrik", "Ivo", "Joaquin", "Kai", "Leif", "Milo", "Niko",
]

LAST_NAMES = [
    "Hawkins", "Bellamy", "Carrow", "Draven", "Esterly", "Fenwick", "Galloway", "Harwood", "Ivarsson", "Jarrett",
    "Kowalczyk", "Lindqvist", "Marchetti", "Nilsen", "Okonkwo", "Pruitt", "Quintero", "Radley", "Sorrentino", "Tverdal",
    "Underhill", "Vasquez", "Whitlock", "Yamamoto", "Zeller", "Abernathy", "Brennan", "Castellan", "Dubois", "Eastman",
    "Farrow", "Grafton", "Holloway", "Iverson", "Jovanovic", "Kessler", "Lindgren", "Moreau", "Novak", "Osgood",
]


def ordinal_picks(team_name):
    return [f"{team_name} {year} {ORDINAL[r]}" for year in PICK_YEARS for r in PICK_ROUNDS]


def age_bucket_for(age):
    for lo, hi, _ in AGE_BUCKETS:
        if lo <= age <= hi:
            return (lo, hi)
    return AGE_BUCKETS[-1][:2]


def _growth_band_for_age(age):
    for lo, hi, g_lo, g_hi in POTENTIAL_GROWTH_BANDS:
        if lo <= age <= hi:
            return g_lo, g_hi
    return None


def compute_potential(age, rating, rng):
    if age >= 30:
        return rating

    g_lo, g_hi = _growth_band_for_age(age)
    rmin, rmax = RATING_RANGE_BY_BUCKET[age_bucket_for(age)]
    ratio = max(0.0, min(1.0, (rating - rmin) / max(1, rmax - rmin)))
    base_growth = g_lo + (g_hi - g_lo) * ratio
    jitter = rng.uniform(-1.0, 1.0)
    growth = max(g_lo, min(g_hi, base_growth + jitter))
    return min(99, rating + round(growth))


def sample_base_rating(rng, age, pos):
    """Samples a non-elite rating (capped at 94; 95+ is reserved for deliberate
    injection of the league's superstar/generational tier). Age-band-specific
    Beta shapes produce the "big crowded middle, thin tails" EA NHL-style curve."""
    bucket = age_bucket_for(age)
    rmin, rmax = RATING_RANGE_BY_BUCKET[bucket]
    a, b = RATING_BETA_PARAMS[bucket]
    x = rng.betavariate(a, b)
    rating = round(rmin + (rmax - rmin) * x)

    if age <= 19 and rng.random() < 0.08:
        rating = min(82, rating + rng.randint(4, 8))  # rare elite prospect
    elif 20 <= age <= 23 and rng.random() < 0.05:
        rating = min(93, rating + rng.randint(5, 10))  # rare breakout

    rating = min(94, rating)
    if pos == "G":
        rating = min(93, rating)
    return max(MIN_RATING, rating)


def compute_cap_hit(age, rating, rng, persona):
    for lo, hi, c_lo, c_hi, mode in CAP_HIT_BANDS:
        if lo <= age <= hi:
            if mode == "flat" or mode == "overpaid":
                cap_hit = rng.uniform(c_lo, c_hi)
            else:  # scaled: tied to rating within the band
                rmin, rmax = RATING_RANGE_BY_BUCKET[age_bucket_for(age)]
                ratio = max(0.0, min(1.0, (rating - rmin) / max(1, rmax - rmin)))
                cap_hit = c_lo + (c_hi - c_lo) * ratio + rng.uniform(-0.3, 0.3)

            cap_hit = max(c_lo, min(c_hi, cap_hit))

            if persona == "cap_strapped":
                cap_hit *= rng.uniform(1.05, 1.2)
            elif persona == "analytics":
                cap_hit *= rng.uniform(0.8, 0.95)

            return cap_hit

    return rng.uniform(2.0, 5.0)


def _unique_name(rng, used_names):
    while True:
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        if name not in used_names:
            used_names.add(name)
            return name


def pick_age_bucket(rng, persona, team_has_teen, league_veteran_count):
    mult = PERSONA_AGE_BIAS[persona]
    weights = [base_w * m for (lo, hi, base_w), m in zip(AGE_BUCKETS, mult)]
    if team_has_teen:
        weights[0] = 0.0
    if league_veteran_count[0] >= MAX_VETERANS_LEAGUEWIDE:
        weights[5] = 0.0

    total = sum(weights)
    if total <= 0:
        return AGE_BUCKETS[2][:2]

    r = rng.uniform(0, total)
    upto = 0.0
    for (lo, hi, _), w in zip(AGE_BUCKETS, weights):
        upto += w
        if r <= upto:
            return (lo, hi)
    return AGE_BUCKETS[-1][:2]


def gen_base_roster(persona, rng, used_names, league_veteran_count, legend_assigned, force_legend=False):
    """Generates name/pos/age/rating only. Potential and cap_hit are computed later,
    after the league-wide elite-rating injection and special-team swaps, since both
    depend on the player's final rating and final team."""
    positions = list(TEMPLATE_POSITIONS)
    rng.shuffle(positions)

    team_has_teen = False
    players = []

    for i, pos in enumerate(positions):
        if force_legend and not legend_assigned[0] and i == 0:
            age = rng.randint(43, 45)
            legend_assigned[0] = True
            league_veteran_count[0] += 1
        else:
            bucket = pick_age_bucket(rng, persona, team_has_teen, league_veteran_count)
            age = rng.randint(bucket[0], bucket[1])
            if bucket == (18, 19):
                team_has_teen = True
            if bucket == (40, 45):
                league_veteran_count[0] += 1

        rating = sample_base_rating(rng, age, pos)
        name = _unique_name(rng, used_names)
        players.append({"name": name, "pos": pos, "age": age, "rating": rating})

    return players


def gen_your_team_roster(rng, used_names, league_veteran_count, legend_assigned):
    """Bespoke composition - 3 aging vets, 2 good young players, 3 depth - since
    Your Team isn't persona-biased like the rivals."""
    positions = list(TEMPLATE_POSITIONS)
    rng.shuffle(positions)

    categories = ["vet"] * 3 + ["young"] * 2 + ["depth"] * 3
    rng.shuffle(categories)

    players = []
    for pos, category in zip(positions, categories):
        if category == "vet":
            age = rng.randint(32, 38)
        elif category == "young":
            age = rng.randint(21, 25)
        else:
            age = rng.randint(26, 31)

        rating = sample_base_rating(rng, age, pos)
        if category == "young":
            floor = rng.randint(80, 88)
            cap = 93 if pos == "G" else 94
            rating = min(cap, max(rating, floor))

        name = _unique_name(rng, used_names)
        players.append({"name": name, "pos": pos, "age": age, "rating": rating})

    return players


def inject_elite_ratings(teams, rng):
    """Forces exactly one 99 (generational center, age 26-29) and NUM_SUPERSTARS
    players rated 95-97 (mostly C/RW, 1-2 D, age 24-29), spread across distinct
    teams so no team ends up with more than one 95+ player."""
    all_entries = [(name, p) for name, t in teams.items() for p in t["players"]]

    centers_in_band = [(t, p) for t, p in all_entries if p["pos"] == "C" and 26 <= p["age"] <= 29]
    if centers_in_band:
        team99, p99 = rng.choice(centers_in_band)
    else:
        team99, p99 = rng.choice([(t, p) for t, p in all_entries if p["pos"] == "C"])
        p99["age"] = rng.randint(26, 29)
    p99["rating"] = 99
    elite_teams = {team99}

    # Prefer ages 26-29 (growth-band floor 0) over 24-25 (floor 1+) for the
    # superstar tier: it keeps "potential >= 97" from being force-floored on
    # more players than the league-wide 3-5 quota can hold.
    def _pref_sort_key(entry):
        return 0 if entry[1]["age"] >= 26 else 1

    d_candidates = [
        (t, p) for t, p in all_entries
        if p["pos"] == "D" and 24 <= p["age"] <= 29 and t not in elite_teams
    ]
    cr_candidates = [
        (t, p) for t, p in all_entries
        if p["pos"] in ("C", "RW") and 24 <= p["age"] <= 29 and t not in elite_teams
    ]
    rng.shuffle(d_candidates)
    rng.shuffle(cr_candidates)
    d_candidates.sort(key=_pref_sort_key)
    cr_candidates.sort(key=_pref_sort_key)

    chosen = 0
    for t, p in d_candidates:
        if chosen >= NUM_SUPERSTAR_D or t in elite_teams:
            continue
        p["rating"] = 95  # defensemen top out at 95
        elite_teams.add(t)
        chosen += 1

    for t, p in cr_candidates:
        if chosen >= NUM_SUPERSTARS:
            break
        if t in elite_teams:
            continue
        # weighted away from exactly 97 - every extra 97 raises collision risk
        # against the league-wide "at most 5 players with potential>=97" cap
        p["rating"] = rng.choices([95, 96, 97], weights=[0.4, 0.35, 0.25])[0]
        elite_teams.add(t)
        chosen += 1


def _avg(values):
    return sum(values) / len(values)


def _swap_rosters(teams, name_a, name_b):
    teams[name_a]["players"], teams[name_b]["players"] = (
        teams[name_b]["players"],
        teams[name_a]["players"],
    )


def _swap_one_player(teams, donor_name, donor_player, target_name, target_player):
    donor_list = teams[donor_name]["players"]
    target_list = teams[target_name]["players"]
    d_idx = donor_list.index(donor_player)
    t_idx = target_list.index(target_player)
    donor_list[d_idx], target_list[t_idx] = target_list[t_idx], donor_list[d_idx]


def ensure_youngest_team(teams, team_name, exclude=frozenset()):
    def avg_age(name):
        return _avg([p["age"] for p in teams[name]["players"]])

    # Must check against the FULL league - an excluded team can still happen to
    # be the true youngest even though it can't be used as a swap partner.
    full_youngest = min(teams, key=avg_age)
    if full_youngest == team_name:
        return

    eligible = [name for name in teams if name != team_name and name not in exclude]
    if not eligible:
        return
    youngest_eligible = min(eligible, key=avg_age)
    if avg_age(youngest_eligible) < avg_age(team_name):
        _swap_rosters(teams, team_name, youngest_eligible)


def ensure_top_n_roster(teams, team_name, n, exclude=frozenset()):
    def avg_rating(name):
        return _avg([p["rating"] for p in teams[name]["players"]])

    # Rank must be computed over the FULL league - an excluded team (e.g. Your
    # Team) can still occupy a top-N slot by chance even though it can't be
    # used as a swap partner, and that has to count against the cutoff.
    full_ranked = sorted(teams, key=lambda name: -avg_rating(name))
    if team_name in full_ranked[:n]:
        return

    eligible = [name for name in teams if name != team_name and name not in exclude]
    if not eligible:
        return
    best_eligible = max(eligible, key=avg_rating)
    if avg_rating(best_eligible) > avg_rating(team_name):
        _swap_rosters(teams, team_name, best_eligible)


def ensure_closest_to_average(teams, team_name, exclude):
    def team_avg(name):
        return _avg([p["rating"] for p in teams[name]["players"]])

    league_avg = _avg([team_avg(name) for name in teams])
    current_dev = abs(team_avg(team_name) - league_avg)

    candidates = [name for name in teams if name != team_name and name not in exclude]
    if not candidates:
        return
    best = min(candidates, key=lambda name: abs(team_avg(name) - league_avg))
    if abs(team_avg(best) - league_avg) < current_dev:
        _swap_rosters(teams, team_name, best)


def ensure_best_young_prospect(teams, team_name, rng):
    """Guarantees team_name owns the single highest-rated 18-20 year old league-wide."""
    candidates = [(name, p) for name, t in teams.items() for p in t["players"] if 18 <= p["age"] <= 20]
    if not candidates:
        p = teams[team_name]["players"][0]
        p["age"] = 19
        p["rating"] = max(p["rating"], 85)
        return

    best_name, best_player = max(candidates, key=lambda np: np[1]["rating"])
    if best_name == team_name:
        return

    same_pos = [p for p in teams[team_name]["players"] if p["pos"] == best_player["pos"]]
    # Prefer giving away a non-teen so the donor team doesn't end up with 2
    # players aged 18-19 (its own plus the one it receives back in the swap).
    non_teen = [p for p in same_pos if p["age"] > 19]
    candidates_for_swap = non_teen or same_pos
    target_player = rng.choice(candidates_for_swap) if candidates_for_swap else teams[team_name]["players"][0]
    _swap_one_player(teams, best_name, best_player, team_name, target_player)


def ensure_team_has_elite(teams, team_name, rng):
    """Guarantees team_name has at least one 95+ rated player, without changing
    the league-wide elite count - it relocates an existing elite player via swap."""
    if any(p["rating"] >= 95 for p in teams[team_name]["players"]):
        return

    donors = [
        (name, p) for name, t in teams.items() if name != team_name
        for p in t["players"] if p["rating"] >= 95
    ]
    if not donors:
        return

    donor_name, donor_player = rng.choice(donors)
    same_pos = [p for p in teams[team_name]["players"] if p["pos"] == donor_player["pos"]]
    # Prefer giving away a non-teen so the donor team doesn't end up with 2
    # players aged 18-19 (its own plus the one it receives back in the swap).
    non_teen = [p for p in same_pos if p["age"] > 19]
    candidates_for_swap = non_teen or same_pos
    target_player = rng.choice(candidates_for_swap) if candidates_for_swap else teams[team_name]["players"][0]
    _swap_one_player(teams, donor_name, donor_player, team_name, target_player)


def ensure_each_team_has_85(teams, rng):
    for info in teams.values():
        if max(p["rating"] for p in info["players"]) < 85:
            best = max(info["players"], key=lambda p: p["rating"])
            bump = rng.randint(85, 88)
            if best["pos"] == "G":
                bump = min(bump, 93)
            best["rating"] = bump


def _guarantee_signature(teams):
    sig = []
    for name in sorted(teams):
        players = teams[name]["players"]
        sig.append((
            name,
            tuple(id(p) for p in players),
            tuple(p["rating"] for p in players),
            tuple(p["age"] for p in players),
        ))
    return tuple(sig)


def apply_special_team_guarantees(teams, rng):
    """Each ensure_* fixes one property, but fixing one can transiently break
    another (e.g. bumping a team to 85+ can bump it past Quebec in the rankings).
    Re-run the whole set until a full pass makes no further changes."""
    # None of the 4 special teams may ever be used as a *donor* for a different
    # special team's fix-up - only as the team being fixed - or one guarantee's
    # swap silently carries away a different team's already-settled roster.
    for _ in range(10):
        before = _guarantee_signature(teams)

        ensure_each_team_has_85(teams, rng)
        ensure_youngest_team(teams, "Saskatoon", exclude={USER, "Quebec", "Hartford"})
        ensure_top_n_roster(teams, "Quebec", 3, exclude={USER, "Saskatoon", "Hartford"})
        ensure_closest_to_average(teams, "Hartford", {USER, "Saskatoon", "Quebec"})
        ensure_best_young_prospect(teams, "Saskatoon", rng)
        ensure_team_has_elite(teams, "Quebec", rng)

        if _guarantee_signature(teams) == before:
            break


def fix_any_double_teens(teams, rng):
    """Brute-force safety net: whole-roster and single-player swaps interacting
    across multiple convergence-loop iterations can, in rare cases, still land
    2 players aged 18-19 on the same team. Bump any extras out of the teen
    bucket entirely rather than trying to prove the swap sequence can't do this."""
    rmin, _ = RATING_RANGE_BY_BUCKET[(20, 23)]
    for t in teams.values():
        teens = [p for p in t["players"] if p["age"] <= 19]
        for extra in teens[1:]:
            extra["age"] = 20
            extra["rating"] = max(extra["rating"], rmin)


def enforce_potential_97_quota(teams, rng):
    """Caps/raises the league-wide count of potential>=97 players (the special
    "generational prospect" tier) into [POTENTIAL_97_MIN, POTENTIAL_97_MAX].
    A player can only be trimmed below 97 if their growth band's own floor
    (rating + g_lo) allows it - otherwise their potential is unavoidably >=97
    and they count as mandatory, same as anyone whose raw rating is already >=97."""
    all_players = [p for t in teams.values() for p in t["players"]]

    mandatory, trimmable = [], []
    for p in all_players:
        if p["potential"] < 97:
            continue
        if p["age"] >= 30:
            mandatory.append(p)
            continue
        g_lo, _ = _growth_band_for_age(p["age"])
        if p["rating"] + g_lo >= 97:
            mandatory.append(p)
        else:
            trimmable.append(p)

    total = len(mandatory) + len(trimmable)

    if total > POTENTIAL_97_MAX:
        rng.shuffle(trimmable)
        for p in trimmable[: total - POTENTIAL_97_MAX]:
            _, g_hi = _growth_band_for_age(p["age"])
            p["potential"] = min(96, p["rating"] + g_hi)
    elif total < POTENTIAL_97_MIN:
        already = {id(p) for p in mandatory} | {id(p) for p in trimmable}
        pool = [p for p in all_players if id(p) not in already and p["age"] < 30 and p["rating"] < 97]
        pool.sort(key=lambda p: -p["rating"])
        for p in pool[: POTENTIAL_97_MIN - total]:
            p["potential"] = rng.randint(97, 99)


def finalize_cap_hits(players, target_lo=None, target_hi=None):
    hi = CAP if target_hi is None else target_hi
    total = sum(p["cap_hit"] for p in players)
    if total > hi:
        scale = (hi - 0.05) / total
        for p in players:
            p["cap_hit"] = round(p["cap_hit"] * scale, 1)

    for p in players:
        if p["age"] <= 21:
            p["cap_hit"] = min(p["cap_hit"], 2.5)
        p["cap_hit"] = max(0.5, round(p["cap_hit"], 1))

    while sum(p["cap_hit"] for p in players) > hi:
        worst = max(players, key=lambda p: p["cap_hit"])
        worst["cap_hit"] = round(worst["cap_hit"] - 0.1, 1)

    if target_lo is not None:
        guard = 0
        while sum(p["cap_hit"] for p in players) < target_lo and guard < 200:
            candidates = [p for p in players if not (p["age"] <= 21 and p["cap_hit"] >= 2.5)]
            if not candidates:
                break
            best = min(candidates, key=lambda p: p["cap_hit"])
            new_val = round(best["cap_hit"] + 0.1, 1)
            if best["age"] <= 21:
                new_val = min(new_val, 2.5)
            best["cap_hit"] = new_val
            guard += 1


def apply_egomaniac_overpay(teams):
    """1-2 clearly overpaid players per egomaniac team: high cap_hit despite a
    below-80 rating. Runs after normal cap_hit computation/finalization, setting
    the overpaid value directly and only scaling the OTHER players to make room -
    scaling the overpaid value itself would risk diluting it back toward market
    rate and defeating the point."""
    rng = random.Random(SEED + 2)
    for info in teams.values():
        if info.get("gm_persona") != "egomaniac":
            continue
        players = info["players"]
        # entry-level deals are capped at $2.5M by league rule, so they can never
        # be "clearly overpaid" - only players old enough for a real contract qualify
        eligible = [p for p in players if p["age"] > 21]
        if not eligible:
            continue

        low_rated = [p for p in eligible if p["rating"] < 80]
        if not low_rated:
            # nobody eligible is actually below 80 - force the worst one down so
            # the "high cap_hit despite rating<80" guarantee still holds
            worst = min(eligible, key=lambda p: p["rating"])
            worst["rating"] = rng.randint(70, 78)
            worst["potential"] = compute_potential(worst["age"], worst["rating"], rng)
            low_rated = [worst]
        low_rated.sort(key=lambda p: p["rating"])

        num_overpaid = min(len(low_rated), rng.choice([1, 2]))
        overpaid = low_rated[:num_overpaid]
        overpaid_ids = {id(p) for p in overpaid}
        others = [p for p in players if id(p) not in overpaid_ids]

        for p in overpaid:
            p["cap_hit"] = round(rng.uniform(7.0, 9.0), 1)

        budget_for_others = CAP - sum(p["cap_hit"] for p in overpaid) - 0.1
        others_total = sum(p["cap_hit"] for p in others)
        if others_total > budget_for_others and others_total > 0:
            scale = max(0.1, budget_for_others / others_total)
            for p in others:
                p["cap_hit"] = round(p["cap_hit"] * scale, 1)

        for p in others:
            if p["age"] <= 21:
                p["cap_hit"] = min(p["cap_hit"], 2.5)
            p["cap_hit"] = max(0.5, round(p["cap_hit"], 1))

        guard = 0
        while sum(p["cap_hit"] for p in players) > CAP and guard < 200:
            trimmable = [p for p in others if p["cap_hit"] > 0.5]
            if not trimmable:
                break
            worst = max(trimmable, key=lambda p: p["cap_hit"])
            worst["cap_hit"] = round(worst["cap_hit"] - 0.1, 1)
            guard += 1


def _age_desc(age, rng):
    if age <= 21:
        return rng.choice(["a teenage prospect", "a fresh-faced rookie", "a raw, young talent"])
    if age <= 25:
        return rng.choice(["a developing young player", "an ascending talent", "a player still finding his game"])
    if age <= 29:
        return rng.choice(["a player entering his prime", "a steady, established pro", "a reliable everyday contributor"])
    return rng.choice(["a grizzled veteran", "a seasoned pro", "a wily old-timer"])


def _pos_desc(pos, rng):
    options = {
        "G": ["battles well in net", "reads shots early", "can get hot for stretches"],
        "D": ["defends the front of the net well", "moves the puck cleanly", "logs tough defensive minutes"],
        "C": ["wins key faceoffs", "drives play through the middle", "sets up teammates well"],
        "LW": ["brings speed off the wing", "finishes well in tight", "forces turnovers on the forecheck"],
        "RW": ["has a quick release", "competes hard along the boards", "creates space with speed"],
    }
    return rng.choice(options[pos])


def generate_scouting_sentence(p, rng):
    age_desc = _age_desc(p["age"], rng)
    pos_desc = _pos_desc(p["pos"], rng)

    gap = p["potential"] - p["rating"]
    if p["age"] >= 30:
        growth_desc = "has settled into what he is at this point in his career"
    elif gap >= 10:
        growth_desc = "still has real untapped upside if he keeps developing"
    elif gap >= 4:
        growth_desc = "has a bit more room to grow into his game"
    else:
        growth_desc = "is close to a finished product already"

    efficiency = p["rating"] / p["cap_hit"] if p["cap_hit"] else 0
    if efficiency >= 18:
        value_desc = "a clear bargain on his current contract"
    elif efficiency >= 12:
        value_desc = "fairly paid for what he brings"
    else:
        value_desc = "carrying a cap hit that's a bit steep for his production"

    sentence = f"{age_desc[0].upper()}{age_desc[1:]} who {pos_desc}; {growth_desc}, and is {value_desc}."
    return sentence


def scouting_line(p, rng):
    return f"{p['name']}: {generate_scouting_sentence(p, rng)}"


def build_league():
    rng = random.Random(SEED)

    teams = {}
    used_names = set()
    league_veteran_count = [0]
    legend_assigned = [False]

    teams[USER] = {
        "gm_persona": None,
        "players": gen_your_team_roster(rng, used_names, league_veteran_count, legend_assigned),
    }
    teams["Saskatoon"] = {
        "gm_persona": "rebuilder",
        "players": gen_base_roster("rebuilder", rng, used_names, league_veteran_count, legend_assigned),
    }
    teams["Quebec"] = {
        "gm_persona": "contender",
        "players": gen_base_roster("contender", rng, used_names, league_veteran_count, legend_assigned),
    }
    teams["Hartford"] = {
        "gm_persona": "egomaniac",
        "players": gen_base_roster("egomaniac", rng, used_names, league_veteran_count, legend_assigned),
    }

    new_names = list(NEW_TEAM_NAMES)
    rng.shuffle(new_names)
    for i, team_name in enumerate(new_names):
        persona = PERSONAS[i % len(PERSONAS)]
        teams[team_name] = {
            "gm_persona": persona,
            "players": gen_base_roster(
                persona, rng, used_names, league_veteran_count, legend_assigned, force_legend=(i == 0)
            ),
        }

    inject_elite_ratings(teams, rng)
    apply_special_team_guarantees(teams, rng)
    fix_any_double_teens(teams, rng)

    for info in teams.values():
        persona = info["gm_persona"]
        for p in info["players"]:
            p["potential"] = compute_potential(p["age"], p["rating"], rng)
            p["cap_hit"] = compute_cap_hit(p["age"], p["rating"], rng, persona)

    enforce_potential_97_quota(teams, rng)

    for name, info in teams.items():
        if name == USER:
            finalize_cap_hits(info["players"], target_lo=37.0, target_hi=38.0)
        elif name == "Quebec":
            finalize_cap_hits(info["players"], target_lo=39.0, target_hi=40.0)
        elif name == "Saskatoon":
            finalize_cap_hits(info["players"], target_hi=25.0)
        else:
            finalize_cap_hits(info["players"], target_hi=CAP)

    apply_egomaniac_overpay(teams)

    final_teams = {}
    for name, info in teams.items():
        entry = {"picks": ordinal_picks(name), "players": info["players"]}
        if name != USER:
            entry["gm_persona"] = info["gm_persona"]
        final_teams[name] = entry

    return {"cap": CAP, "teams": final_teams}


def validate_league(league):
    cap = league["cap"]
    all_names = set()
    leaguewide_veterans = 0
    leaguewide_99 = 0
    leaguewide_97plus_potential = 0

    for team_name, team in league["teams"].items():
        assert len(team["players"]) == 8, f"{team_name} has {len(team['players'])} players"
        assert len(team["picks"]) == 28, f"{team_name} has {len(team['picks'])} picks"

        cap_used = round(sum(p["cap_hit"] for p in team["players"]), 2)
        assert cap_used <= cap + 1e-9, f"{team_name} over cap: {cap_used}"

        pos_counts = {}
        for p in team["players"]:
            pos_counts[p["pos"]] = pos_counts.get(p["pos"], 0) + 1
        assert pos_counts.get("G", 0) >= 1, f"{team_name} has no goalie"
        assert 2 <= pos_counts.get("D", 0) <= 3, f"{team_name} has {pos_counts.get('D', 0)} D"

        teens = sum(1 for p in team["players"] if p["age"] <= 19)
        assert teens <= 1, f"{team_name} has {teens} players aged 18-19"

        ninety_five_plus = sum(1 for p in team["players"] if p["rating"] >= 95)
        assert ninety_five_plus <= 1, f"{team_name} has {ninety_five_plus} players rated 95+"
        assert max(p["rating"] for p in team["players"]) >= 85, f"{team_name} has no 85+ player"

        for p in team["players"]:
            assert p["name"] not in all_names, f"duplicate player name {p['name']}"
            all_names.add(p["name"])

            assert 18 <= p["age"] <= 45, f"{p['name']} age {p['age']} out of range"
            assert MIN_RATING <= p["rating"] <= MAX_RATING, f"{p['name']} rating out of range"
            if p["rating"] == MAX_RATING:
                leaguewide_99 += 1
            if p["potential"] >= 97:
                leaguewide_97plus_potential += 1
            if p["pos"] == "G":
                assert p["rating"] <= 93, f"{p['name']} goalie rated above 93"
            if p["pos"] == "D":
                assert p["rating"] <= 95, f"{p['name']} defenseman rated above 95"
            if p["age"] >= 40:
                leaguewide_veterans += 1
            if p["age"] <= 21:
                assert p["cap_hit"] <= 2.5, f"{p['name']} entry-level cap_hit too high"

            if p["age"] >= 30:
                assert p["potential"] == p["rating"], f"{p['name']} potential/rating mismatch"
            else:
                g_lo, g_hi = _growth_band_for_age(p["age"])
                assert p["rating"] + g_lo <= p["potential"], f"{p['name']} potential below growth floor"
                if p["potential"] < 97:
                    assert p["potential"] <= min(99, p["rating"] + g_hi), (
                        f"{p['name']} potential too high for age band"
                    )

        if team_name != USER:
            assert "gm_persona" in team, f"{team_name} missing gm_persona"
            assert team["gm_persona"] in PERSONAS, f"{team_name} has unknown persona"
        else:
            assert "gm_persona" not in team, "Your Team should not have a gm_persona"

    assert leaguewide_veterans <= MAX_VETERANS_LEAGUEWIDE, f"{leaguewide_veterans} players aged 40+"
    assert leaguewide_99 == 1, f"{leaguewide_99} players rated 99, expected exactly 1"
    assert POTENTIAL_97_MIN <= leaguewide_97plus_potential <= POTENTIAL_97_MAX, (
        f"{leaguewide_97plus_potential} players with potential>=97"
    )

    # special-team role checks
    teams = league["teams"]

    def avg_rating(name):
        return _avg([p["rating"] for p in teams[name]["players"]])

    def avg_age(name):
        return _avg([p["age"] for p in teams[name]["players"]])

    your_cap = round(sum(p["cap_hit"] for p in teams[USER]["players"]), 2)
    assert 36.5 <= your_cap <= 38.5, f"Your Team cap_used {your_cap} not ~2-3M under cap"
    ages_sorted = sorted(p["age"] for p in teams[USER]["players"])
    assert sum(1 for a in ages_sorted if a >= 32) >= 2, "Your Team missing aging vets"
    assert sum(1 for p in teams[USER]["players"] if p["age"] <= 25 and p["rating"] >= 80) >= 2, (
        "Your Team missing good young players"
    )

    youngest = min(teams, key=avg_age)
    assert youngest == "Saskatoon", f"Saskatoon is not the youngest roster (that's {youngest})"

    best_1820 = max(
        ((name, p) for name, t in teams.items() for p in t["players"] if 18 <= p["age"] <= 20),
        key=lambda np: np[1]["rating"],
        default=(None, None),
    )
    assert best_1820[0] == "Saskatoon", "Saskatoon doesn't own the league's best 18-20 prospect"

    ranked_by_strength = sorted(teams, key=lambda name: -avg_rating(name))
    assert "Quebec" in ranked_by_strength[:3], "Quebec is not a top-3 roster"
    quebec_cap = round(sum(p["cap_hit"] for p in teams["Quebec"]["players"]), 2)
    assert 39.0 <= quebec_cap <= cap + 1e-9, f"Quebec cap_used {quebec_cap} not within 1M of cap"
    assert any(p["rating"] >= 95 for p in teams["Quebec"]["players"]), "Quebec has no 95+ player"

    hartford_overpaid = [p for p in teams["Hartford"]["players"] if p["cap_hit"] >= 6.0 and p["rating"] < 80]
    assert 1 <= len(hartford_overpaid) <= 2, f"Hartford has {len(hartford_overpaid)} overpaid players"


def main():
    league = build_league()
    validate_league(league)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    teams_path = DATA_DIR / "teams.json"
    seed_path = DATA_DIR / "teams.seed.json"
    scouting_path = DATA_DIR / "scouting.txt"

    with open(teams_path, "w", encoding="utf-8") as f:
        json.dump(league, f, indent=2)
    with open(seed_path, "w", encoding="utf-8") as f:
        json.dump(league, f, indent=2)

    rng = random.Random(SEED + 1)
    lines = []
    for team_name in sorted(league["teams"]):
        for p in league["teams"][team_name]["players"]:
            lines.append(scouting_line(p, rng))
    with open(scouting_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Wrote {len(league['teams'])} teams ({sum(len(t['players']) for t in league['teams'].values())} players) to {teams_path}")


if __name__ == "__main__":
    main()
