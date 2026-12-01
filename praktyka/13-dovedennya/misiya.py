from ev3dev2.motor import MoveTank, OUTPUT_A, OUTPUT_B, SpeedPercent
from ev3dev2.sensor import INPUT_1, INPUT_2, INPUT_3
from ev3dev2.sensor.lego import UltrasonicSensor, GyroSensor, ColorSensor
import time

tank = MoveTank(OUTPUT_A, OUTPUT_B)
ultra = UltrasonicSensor(INPUT_2)
gyro = GyroSensor(INPUT_3)
kolir = ColorSensor(INPUT_1)
time.sleep(0.5)
gyro.reset()

STINA = 20
START_ZARYAD = 100
NYZKYI_ZARYAD = 35
VYTRATA_PATRUL = 1.5
VYTRATA_BAZA = 0.75
ZARYADKA_SHVYD = 25.0
ZAIZD_S = 1.2
KP_KURS = 1.0

ZHOVTYI_R = 150
ZHOVTYI_B = 100

MARSHRUT = [1, -1]


def na_bazi():
    r, g, b = kolir.rgb
    return r > ZHOVTYI_R and g > ZHOVTYI_R * 0.7 and b < ZHOVTYI_B


TAIMAUT = {
    "patrul": 25,
    "na_bazu": 30,
    "povorot": 6,
    "zaryadka": 10,
}

stan = "patrul"
START = time.time()
vkhid = time.time()
zaryad = START_ZARYAD
krok = 0
nazad = []
kurs = 0
pislya = "patrul"
ostannii = time.time()


def t():
    return "%.1f" % (time.time() - START)


def perekhid(novyi):
    global stan, vkhid
    print(t(), "с ", stan, "->", novyi, "  заряд", round(zaryad), "%")
    stan = novyi
    vkhid = time.time()
    if novyi in ("zaryadka", "gotovo"):
        tank.off()


def povernuty(kut, kudy, potim):
    global kurs, pislya
    kurs += kut * kudy
    pislya = potim
    tank.off()
    perekhid("povorot")


def priamo(shvydkist):
    pomylka = kurs - gyro.angle
    popravka = max(-10, min(10, KP_KURS * pomylka))
    tank.on(SpeedPercent(shvydkist + popravka), SpeedPercent(shvydkist - popravka))


def dodomu():
    global nazad
    nazad = [-k for k in reversed(MARSHRUT[:krok])]
    povernuty(180, 1, "na_bazu")


print("старт: patrul, заряд", START_ZARYAD, "%")

while stan != "gotovo":
    d = ultra.distance_centimeters
    if d < 3:
        d = 255
    teper = time.time()
    dt = teper - ostannii
    ostannii = teper

    if stan == "patrul":
        priamo(30)
        zaryad -= VYTRATA_PATRUL * dt
        if zaryad < NYZKYI_ZARYAD:
            print(t(), "с  мало заряду — назад, не доїхавши")
            dodomu()
        elif d < STINA:
            if krok == 1:
                print(t(), "с  П1")
            if krok < len(MARSHRUT):
                kudy = MARSHRUT[krok]
                krok += 1
                povernuty(90, kudy, "patrul")
            else:
                print(t(), "с  П2")
                dodomu()

    elif stan == "na_bazu":
        priamo(25)
        zaryad -= VYTRATA_BAZA * dt
        if na_bazi():
            print(t(), "с  край бази: rgb", kolir.rgb)
            perekhid("zaizd")
        elif d < STINA and nazad:
            povernuty(90, nazad.pop(0), "na_bazu")
        elif d < STINA:
            print(t(), "с  стіна, але не база: rgb", kolir.rgb)
            povernuty(90, -1, "na_bazu")

    elif stan == "zaizd":
        priamo(25)
        zaryad -= VYTRATA_BAZA * dt
        if d < STINA or teper - vkhid > ZAIZD_S:
            tank.off()
            if na_bazi():
                print(t(), "с  на базі: rgb", kolir.rgb)
                perekhid("zaryadka")
            else:
                print(t(), "с  проїхав базу наскрізь: rgb", kolir.rgb)
                povernuty(180, 1, "na_bazu")

    elif stan == "povorot":
        pomylka = kurs - gyro.angle
        if abs(pomylka) <= 2:
            tank.off()
            perekhid(pislya)
        else:
            s = max(6, min(20, abs(pomylka) * 0.4))
            if pomylka < 0:
                s = -s
            tank.on(SpeedPercent(s), SpeedPercent(-s))

    elif stan == "zaryadka":
        zaryad = min(100, zaryad + ZARYADKA_SHVYD * dt)
        if zaryad >= 100:
            perekhid("gotovo")

    if zaryad <= 0 and stan != "zaryadka":
        print(t(), "с  розрядився поза базою у стані", stan)
        tank.off()
        break

    if stan in TAIMAUT and teper - vkhid > TAIMAUT[stan]:
        print(t(), "с  таймаут у стані", stan)
        tank.off()
        break

    time.sleep(0.05)

print("кінець:", t(), "с, заряд", round(zaryad), "%")
