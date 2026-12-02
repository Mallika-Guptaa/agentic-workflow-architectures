t = temperatures(data=data)
state = temperatures(data=t)
for i in range(8):
    state = cool(values=state)
    if below(values=state):
        break
result = mean_temperature(values=state)
