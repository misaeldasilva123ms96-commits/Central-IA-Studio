"""Dell CPU reference, central100-v1, 2 threads, 2048 context, batch 128, 96 output."""

PILOT = {'qwen35-demo': {'name': 'Qwen3.5 0.8B',
                 'sha256': 'bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517',
                 'size': 532517120,
                 'peak': 824,
                 'quality': 12,
                 'speed': 14.13,
                 'code': 0,
                 'reasoning': 6,
                 'portuguese': 1},
 'minicpm5-2': {'name': 'MiniCPM5 2B',
                'sha256': 'ec2d5801640099e97d8d7e8003ad4d81f336e757811f03a26173dddf386602fd',
                'size': 1561318368,
                'peak': 2371,
                'quality': 34,
                'speed': 9.1,
                'code': 3,
                'reasoning': 6,
                'portuguese': 4},
 'qwen3-17': {'name': 'Qwen3 1.7B',
              'sha256': 'b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897',
              'size': 1107409472,
              'peak': 1890,
              'quality': 18,
              'speed': 11.52,
              'code': 0,
              'reasoning': 5,
              'portuguese': 4},
 'qwen35-2': {'name': 'Qwen3.5 2B',
              'sha256': '57a1085840f497d764a7fc5d346922dbde961efb54cc792ea81d694fd846a1d8',
              'size': 1396198496,
              'peak': 1912,
              'quality': 34,
              'speed': 9.99,
              'code': 3,
              'reasoning': 7,
              'portuguese': 6}}


FLOORS = {"qwen35-demo": 3072, "qwen35-2": 4096, "qwen3-17": 4096, "minicpm5-2": 4608}


def pilot_choices(profile, cores, available):
    """Fixed reference only. No score for actual tool execution in this protocol."""
    if profile["below_minimum"] or profile["unconfirmed_cpu"] or cores < 2:
        return {}
    eligible = {}
    for key, row in PILOT.items():
        # Peak includes KV for this exact context. Do not add shared VRAM.
        floor = max(FLOORS[key], row["peak"] + 2048)
        if available >= floor * 1024**2:
            eligible[key] = row
    if not eligible:
        return {}
    fastest = max(row["speed"] for row in eligible.values())
    best = max(row["quality"] for row in eligible.values())

    def score(row, purpose):
        if purpose == "memory":
            return -row["peak"]
        if purpose == "balanced":
            return min(row["quality"]/best, row["speed"]/fastest)
        return row[purpose]

    picks = {}
    for purpose in ("speed", "quality", "balanced", "code", "reasoning", "portuguese", "memory"):
        key = max(eligible, key=lambda k: (score(eligible[k], purpose), -eligible[k]["peak"]))
        if score(eligible[key], purpose):
            picks[purpose] = key
    return picks
