import bloodshot

assert bloodshot.frame_to_ns(57) == 950_000_000
print(bloodshot.frame_to_ns(1, fps=24))  # 41666666
