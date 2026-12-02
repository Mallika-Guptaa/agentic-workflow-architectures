"""Trusted, immutable pilot functions. Synthetic analytical benchmarks, not library substitutes."""
def temperatures(data): return list(data)
def loads(data): return list(data)
def to_kelvin(values): return [x + 273.15 for x in values]
def kw_to_mw(values): return [x / 1000 for x in values]
def mean_temperature(values): return sum(values) / len(values)
def minimum(values): return min(values)
def maximum(values): return max(values)
def spread(low, high): return high - low
def cool(values): return [(x + 273.15) / 2 for x in values]
def below(values): return max(values) <= 280
def total(values): return sum(values)
def dc_flow(values):
    # Three-bus triangle, slack bus 0, each line x=0.1 pu, base=1 MW.
    a, b = values
    return [-(2*a+b)/30, -(a+2*b)/30]
def power_summary(demand, angles): return [demand] + angles
def shed(values): return [x * 0.8 for x in values]
def adequate(values): return sum(values) <= 2
