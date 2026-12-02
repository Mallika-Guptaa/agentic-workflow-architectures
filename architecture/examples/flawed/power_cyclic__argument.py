p = loads(data=data)
state = kw_to_mw(wrong=p)
for i in range(8):
    state = shed(values=state)
    if adequate(values=state):
        break
result = dc_flow(values=state)
