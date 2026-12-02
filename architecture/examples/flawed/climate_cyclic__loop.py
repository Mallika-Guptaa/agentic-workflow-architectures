t = temperatures(data=data)
state = to_kelvin(values=t)
for i in range(1):
    state = cool(values=state)
    if below(values=state):
        break
result = mean_temperature(values=state)
