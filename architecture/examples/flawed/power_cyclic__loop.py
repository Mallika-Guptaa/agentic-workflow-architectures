p = loads(data=data)
state = kw_to_mw(values=p)
for i in range(1):
    state = shed(values=state)
    if adequate(values=state):
        break
result = dc_flow(values=state)
