STATE(Forward)
STATE(Stop)

TRANSITION(Forward, Stop, "front_obstacle")

CMD(Forward, vx=0.4, omega=0.0, status="moving")
CMD(Stop, vx=0.0, omega=0.0, status="idle")

