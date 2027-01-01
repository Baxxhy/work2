def check_case(case):
    import pandas as pd
    left, right = case['args'][:2]
    try:
        result = target(*case['args'], **case['kwargs'])
    except Exception as exc:
        raise AssertionError('valid cross merge must return the cartesian product') from exc
    assert len(result) == len(left) * len(right)
    suffixes = case.get('kwargs', {}).get('suffixes', ('_x', '_y'))
    lcols, rcols = list(left.columns), list(right.columns)
    overlap = set(lcols) & set(rcols)
    lout = {c: (str(c) + str(suffixes[0]) if c in overlap and suffixes[0] is not None else c) for c in lcols}
    rout = {c: (str(c) + str(suffixes[1]) if c in overlap and suffixes[1] is not None else c) for c in rcols}
    nleft, nright = len(left), len(right)
    # The specification constrains left-key order, but not the ordering of
    # right rows. Each contiguous right-row group must preserve all left rows.
    seen_right = []
    for block in range(nright):
        rows = result.iloc[block * nleft:(block + 1) * nleft]
        for i in range(nleft):
            for col in lcols:
                actual, expected = rows.iloc[i][lout[col]], left.iloc[i][col]
                assert actual == expected or (pd.isna(actual) and pd.isna(expected))
        if nleft:
            seen_right.append(tuple(rows.iloc[0][rout[col]] for col in rcols))
            for j in range(1, nleft):
                for col in rcols:
                    actual, first = rows.iloc[j][rout[col]], rows.iloc[0][rout[col]]
                    assert actual == first or (pd.isna(actual) and pd.isna(first))
    expected_right = [tuple(right.iloc[j][col] for col in rcols) for j in range(nright)]
    def same(a, b):
        return all(x == y or (pd.isna(x) and pd.isna(y)) for x, y in zip(a, b))
    if nleft:
        assert len(seen_right) == len(expected_right)
        unmatched = list(expected_right)
        for row in seen_right:
            match = next((k for k, exp in enumerate(unmatched) if same(row, exp)), None)
            assert match is not None
            unmatched.pop(match)
