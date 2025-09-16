import random

def compute_rcv_winner(ballots, candidates=None):
    if candidates is None:
        candidates = {c for b in ballots for c in b}
    counts = {c: 0 for c in candidates}
    for b in ballots:
        for choice in b:
            if choice in candidates:
                counts[choice] += 1; break
    if len(set(counts.values())) == 1:
        return random.choice(list(candidates)), 1/len(candidates)
    total = sum(counts.values())
    for cand, cnt in counts.items():
        if cnt > total / 2: return cand, cnt / total
    min_votes = min(counts.values())
    lowest_candidates = [c for c, v in counts.items() if v == min_votes]
    if len(lowest_candidates) == 1:
        new_candidates = candidates - set(lowest_candidates)
        return compute_rcv_winner(ballots, new_candidates)
    best_majority = -1; best_elims = []
    for elim in lowest_candidates:
        new_candidates = candidates - {elim}
        winner, majority = compute_rcv_winner(ballots, new_candidates)
        if majority > best_majority:
            best_majority = majority; best_elims = [elim]
        elif majority == best_majority:
            best_elims.append(elim)
    chosen_elim = random.choice(best_elims)
    return compute_rcv_winner(ballots, candidates - {chosen_elim})
