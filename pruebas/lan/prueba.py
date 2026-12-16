"""Dos rondas LAN con las ventanas del proyecto, temporizadores sin aceleración y SQLite temporal."""
import json
import os
import socket
import sys
import time
import traceback
from pathlib import Path

from PIL import ImageGrab
from cliente_py.cliente_app import ClienteApp
from comun_py.modelo import Usuario, TipoJuego
from comun_py.protocolo import TipoMensaje as T
from servidor_py.bd.round_store import RoundStore
from servidor_py.servidor_app import ServidorApp

role = sys.argv[1]
players = ("ana", "luis")
ip = socket.gethostbyname(socket.gethostname())
out = Path("/evidencia")
if not out.is_dir() or not __debug__:
    raise SystemExit("Ejecuta simular.ps1 con Docker y las comprobaciones activadas.")
clock = time.monotonic
print(role, ip, "PID", os.getpid())


def publish(name, data=True):
    tmp = out / (name + ".part")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    tmp.rename(out / (name + ".json"))


def read(name):
    return json.loads((out / (name + ".json")).read_text())


def wait(condition, label, limit=45):
    start = clock()
    while not condition():
        if clock() - start > limit:
            raise TimeoutError(f"{role} esperando {label}")
        yield 50


def signal(name):
    yield from wait(lambda: (out / (name + ".json")).exists(), name)
    return read(name)


def both(stage):
    results = {}
    for name in players:
        results[name] = yield from signal(f"{stage}-{name}")
    return results


def fill(widget, text):
    widget.delete(0, "end")
    widget.insert(0, text)


def capture(widget, name):
    widget.update_idletasks()
    x, y = widget.winfo_rootx(), widget.winfo_rooty()
    box = (x, y, x + widget.winfo_width(), y + widget.winfo_height())
    ImageGrab.grab(bbox=box, xdisplay=os.environ["DISPLAY"]).save(out / f"{role}-{name}.png")


def cards(arena):
    return {card.serial: card.numeros for card in arena._cartones}


class Player(ClienteApp):
    def __init__(self):
        self.winners = []
        self.starts = []
        self.draws = []
        self.resets = 0
        super().__init__()

    def _manejar_mensaje(self, client, msg):
        super()._manejar_mensaje(client, msg)
        if msg.tipo == T.GANADOR:
            self.winners.append(msg.obtener_datos())
        elif msg.tipo == T.INICIO_JUEGO:
            self.starts.append(msg.obtener_datos()["modalidad"])
            self.draws = []
        elif msg.tipo == T.BOLITA:
            data = msg.obtener_datos()
            if self.draws:
                assert data["historial"] == self.draws + [data["numero"]]
            else:
                assert len(data["historial"]) == (15 if len(self.starts) == 2 else 1)
            self.draws = list(data["historial"])
            assert self.draws[-1] == data["numero"]
        elif msg.tipo == T.NUEVA_RONDA:
            self.resets += 1
        elif msg.tipo in (T.LOGIN_ERROR, T.ERROR):
            raise AssertionError(msg.obtener_datos())


def login(app, stage):
    yield from signal(stage)
    fill(app._entry_ip, socket.gethostbyname("servidor"))
    fill(app._entry_id, role)
    fill(app._entry_pass, "prueba-lan")
    app._btn_conectar.invoke()
    yield from wait(lambda: app._arena and app._arena._precio_carton == 0.10, "login TCP")
    assert app._arena._premio_partida == 1.20
    assert app._arena._usuario.id == role
    return app._arena


def buy(arena, count, remaining):
    arena._combo_cantidad.set(str(count))
    arena._btn_comprar.invoke()
    yield from wait(lambda: len(arena._cartones) == count and arena._usuario.saldo == remaining,
                    "compra y saldo")
    print(f"Compra de {count} cartones, saldo {remaining:.2f}")
    return cards(arena)


def play(app):
    a = yield from login(app, "servidor")
    assert a._usuario.saldo == 0.30
    count, balance = (3, 0.00) if role == "ana" else (1, 0.20)
    original = yield from buy(a, count, balance)
    publish("compra-" + role, {"ip": ip, "cartones": original, "saldo": balance})
    yield from wait(lambda: app._arena is None and app._cliente is None, "reinicio durante la venta")
    a = yield from login(app, "venta")
    yield from wait(lambda: len(a._cartones) == count, "recuperación de la venta")
    assert cards(a) == original and a._usuario.saldo == balance
    assert not a._partida_en_curso and not a._historial
    assert a._btn_comprar.cget("state") == "normal"
    publish("venta-" + role)
    yield from wait(lambda: len(a._historial) == 15, "primeras 15 bolitas")
    assert a._partida_en_curso and a._btn_comprar.cget("state") == "disabled"
    assert a._modalidad == TipoJuego.CARTON_LLENO
    first = list(a._historial)
    # Con solo 15 números un cartón lleno todavía es imposible.
    a._btn_cantar_bingo.invoke()
    yield from wait(lambda: "Bingo rechazado" in a._lbl_mensaje.cget("text"), "rechazo anticipado")
    publish("antes-" + role, first)
    yield from wait(lambda: app._arena is None and app._cliente is None, "cierre del servidor")
    a = yield from login(app, "reinicio")
    yield from wait(lambda: len(a._historial) == 15, "recuperación")
    assert a._historial == first and cards(a) == original and a._usuario.saldo == balance
    assert a._modalidad == TipoJuego.CARTON_LLENO and a._partida_en_curso
    print("Recuperados cartones, historial, modalidad y saldo")
    yield 250
    capture(app, "recuperada")
    publish("restaurado-" + role)
    for n in (1, 2):
        if n == 2:
            second = yield from buy(a, 1, round(balance - 0.10, 2))
            publish("segunda-" + role, second)
        yield from wait(lambda: len(a._historial) == 75, f"75 bolitas, ronda {n}")
        assert set(a._historial) == set(range(1, 76)) and app.draws == a._historial
        assert a._partida_en_curso
        publish(f"sorteo{n}-{role}", a._historial)
        assert a._pendientes_automarcado
        number, deadline = min(a._pendientes_automarcado.items(), key=lambda pair: pair[1])
        assert a._hay_celda_sin_marcar(number)
        if n == 1 and role == "ana":
            view = next(iter(a._vistas_carton.values()))
            clicks = 0
            for row in range(5):
                for col in range(5):
                    if not view.carton.marcados[row][col]:
                        view._botones[row][col].invoke()
                        clicks += 1
                        assert view.carton.marcados[row][col]
            assert clicks > 0 and a._tiene_carton_ganador
            print("Casillas marcadas manualmente:", clicks)
            yield from signal("sorteo1-luis")
            yield 250
            capture(app, "manual")
            a._btn_cantar_bingo.invoke()
        elif n == 2:
            yield from wait(lambda: not a._hay_celda_sin_marcar(number), "automarcado")
            assert clock() >= deadline
            print(f"Marcado automático de {number} en {clock() - deadline + 10:.2f} s")
            yield from wait(lambda: a._deadline_autobingo is not None, "cartón ganador")
            auto = a._deadline_autobingo
            yield 250
            capture(app, "automatico")
        yield from wait(lambda: len(app.winners) == n, "resultado")
        winner = app.winners[-1]
        assert winner["premio"] == 1.20
        if n == 1:
            assert winner["id"] == "ana"
        elif winner["id"] == role:
            assert clock() >= auto
            print(f"Canto automático en {clock() - auto + 10:.2f} s")
        balance = round(balance - (0.10 if n == 2 else 0) + (1.20 if winner["id"] == role else 0), 2)
        assert a._usuario.saldo == balance and not a._partida_en_curso
        yield 200
        capture(a._modal_ganador, f"premio{n}")
        a._modal_ganador.destroy()
        publish(f"resultado{n}-{role}", {"ganador": winner, "saldo": balance})
        print("Ronda", n, winner, "Saldo", balance)
        yield from wait(lambda: app.resets == n, "nueva ronda")
        assert not a._historial and not a._cartones and not a._bolitas_cantadas
        assert a._btn_comprar.cget("state") == "normal"
        publish(f"limpio{n}-{role}")
    yield from signal("resumen")

class Host(ServidorApp):
    def __init__(self):
        self.winners = []
        super().__init__()

    def _manejar_ganador(self, info):
        self.winners.append(info)
        # Aceptar el diálogo modal de Tk como lo haría el administrador.
        self.after(250, lambda: self.tk.call(".__tk__messagebox.ok", "invoke"))
        super()._manejar_ganador(info)


def start(panel):
    panel._btn_iniciar.invoke()
    assert panel._combo_modalidad.cget("state") == "disabled"
    assert panel._servidor.gestor.get_modalidad_activa() == TipoJuego.CARTON_LLENO


def draw(panel, count):
    for _ in range(count):
        assert panel._btn_sacar.cget("state") == "normal"
        panel._btn_sacar.invoke()
        yield 45
    return panel._servidor.gestor.get_historial_ordenado()


def host(app):
    app._entry_admin_pass.insert(0, "admin123")
    app._intentar_login_admin()
    s, p = app._servidor, app._panel_control
    assert s is not None
    if role == "inicio":
        for name in players:
            assert s.dao.registrar_usuario(Usuario(name, name.title(), saldo=0.30), "prueba-lan")
        fill(p._entry_precio, "0.10")
        fill(p._entry_premio, "1.20")
        p._btn_aplicar_montos.invoke()
        p._combo_modalidad.set(TipoJuego.CARTON_LLENO.value)
        p._al_cambiar_modalidad(p._combo_modalidad.get())
        publish("servidor", ip)
        purchases = yield from both("compra")
        assert len({ip, purchases["ana"]["ip"], purchases["luis"]["ip"]}) == 3
        assert s.total_cartones_vendidos() == 4 and len(s.obtener_usuarios_conectados()) == 2
        print("Cierre durante la venta con cuatro cartones vendidos.")
        return

    if role == "venta":
        assert not s.gestor.is_partida_en_curso() and s.total_cartones_vendidos() == 4
        assert (s.precio_carton, s.premio_partida) == (0.10, 1.20)
        publish("venta")
        yield from both("venta")
        print("Venta recuperada con el precio y el premio originales.")
        start(p)
        first = yield from draw(p, 15)
        clients = yield from both("antes")
        assert clients["ana"] == first == clients["luis"]
        capture(app, "turno15")
        print("15 números idénticos. Cierre del primer proceso con la partida activa.")
        return

    assert s.gestor.is_partida_en_curso() and s.total_cartones_vendidos() == 4
    assert s.gestor.get_historial_ordenado() == read("antes-ana")
    assert p._combo_modalidad.cget("state") == "disabled"
    assert (s.precio_carton, s.premio_partida) == (0.10, 1.20)
    publish("reinicio")
    yield from both("restaurado")
    assert len(s.obtener_usuarios_conectados()) == 2
    report = {
        "IP servidor": ip, "IP Ana": read("compra-ana")["ip"], "IP Luis": read("compra-luis")["ip"],
        "Cartones recuperados": 4, "Bolitas recuperadas": 15, "Bingos prematuros rechazados": 2,
        "Reinicios verificados": ["Durante la venta", "Durante el sorteo"],
        "Rondas": []
    }
    for n in (1, 2):
        if n == 2:
            yield from both("segunda")
            assert s.total_cartones_vendidos() == 2
            start(p)
        history = yield from draw(p, 60 if n == 1 else 75)
        assert p._btn_sacar.cget("state") == "disabled"
        assert len(history) == len(set(history)) == 75
        capture(app, f"turno75-ronda{n}")
        histories = yield from both(f"sorteo{n}")
        assert histories["ana"] == history == histories["luis"]
        print(f"Ronda {n}: los tres equipos registran las mismas 75 bolitas en el mismo orden")
        result = yield from both(f"resultado{n}")
        yield from wait(lambda: len(app.winners) == n, "premio")
        winner = app.winners[n - 1]
        assert result["ana"]["ganador"] == winner == result["luis"]["ganador"]
        player = winner["id"]
        sold = read(f"compra-{player}")["cartones"] if n == 1 else read(f"segunda-{player}")
        assert winner["serial"] in sold
        money = {name: s.dao.obtener_por_id(name).saldo for name in players}
        assert money == {name: result[name]["saldo"] for name in players}
        assert round(sum(money.values()), 2) == (1.40 if n == 1 else 2.40)
        assert not s.gestor.is_partida_en_curso() and s.total_cartones_vendidos() == 0
        assert not RoundStore.load_cards() and RoundStore.load_game() is None
        p._btn_nueva_ronda.invoke()
        yield from both(f"limpio{n}")
        assert not s.gestor.get_historial_ordenado()
        assert p._combo_modalidad.cget("state") == "normal"
        report["Rondas"].append({
            "Ronda": n, "Canto": "manual" if n == 1 else "automático",
            "Bolitas únicas en el mismo orden": len(history), "Premio único": winner,
            "Saldos comprobados en SQLite y ambos clientes": money, "Tableros limpios": True
        })
    capture(app, "final")
    publish("resumen", report)
    print("Simulación completada, saldos y tableros comprobados.")
    yield 500


app = Player() if role in players else Host()
scenario = play(app) if role in players else host(app)
success = False


def advance():
    global success
    try:
        delay = next(scenario)
    except StopIteration:
        success = True
        app.quit()
    else:
        app.after(delay, advance)


def fail(*error):
    traceback.print_exception(*error)
    app.quit()


app.report_callback_exception = fail
app.after(150, advance)
app.after(120000, app.quit)
app.mainloop()
if not success:
    capture(app, "error")
app._al_cerrar()
sys.exit(0 if success else 1)
