t = temperatures(data="bad")
state = to_kelvin(values=t)
for i in range(8):
    state = cool(values=state)
    if below(values=state):
        break
result = mean_temperature(values=state)
