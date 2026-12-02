p = loads(data=data)
state = loads(data=p)
for i in range(8):
    state = shed(values=state)
    if adequate(values=state):
        break
result = dc_flow(values=state)
