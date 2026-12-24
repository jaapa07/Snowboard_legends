import jobs_paint, prompts
P = dict(prompts.RIDERS)
P["mika"] = P["mika"].replace("two short thick dark brown braids that stick out to the sides below her beanie, clear of the shoulders,", "two very short thick dark brown pigtails sticking straight out to the left and to the right at ear height below her beanie, far above the shoulders, bare neck,")
P["luna"] = P["luna"].replace("long silver lavender hair gathered in one high ponytail behind her head, clear of the shoulders,", "silver lavender hair tied on top of her head in one short bouncy ponytail that points up, bare neck, no hair on the shoulders and no loose hair behind her back,")
assert P["mika"] != prompts.RIDERS["mika"] and P["luna"] != prompts.RIDERS["luna"]
JOBS = {"paint_turn": jobs_paint.T, "front_mika_b": prompts.STYLE + P["mika"] + prompts.POSE, "front_luna_b": prompts.STYLE + P["luna"] + prompts.POSE}
