"""Asignación en Morelia, episodio 10."""
from modelo import medir, cifras, costo_total

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
AQUI = Path(__file__).resolve().parent
ANCHO, ALTO, FPS, DURACION = 1080, 1920, 30, 60.0
SLUG = "asignacion-hungaro"
SALIDA = AQUI / f"{SLUG}-9x16-v200.mp4"

# Paleta fija de la serie.
FONDO = (11, 34, 57)          # #0B2239 mapa nocturno
FONDO_OSCURO = (6, 20, 36)
CARBON = (19, 19, 21)
VINO = (128, 0, 30)           # solo cabecera y leyenda
VINO_OSCURO = (74, 0, 18)
DORADO = (204, 167, 87)       # #CCA757 resultado
CIAN = (53, 208, 230)         # #35D0E6 repartidores
CORAL = (255, 122, 89)        # #FF7A59 voraz
CREMA = (243, 232, 206)
BLANCO = (250, 248, 242)
GRIS = (168, 182, 196)
GRIS_OSCURO = (96, 112, 128)

# Geometría de pantalla: cabecera, mapa protagonista y panel inferior.
MAPA_X, MAPA_Y, MAPA_ANCHO, MAPA_ALTO = 36, 214, 1008, 1188
PANEL_Y, PANEL_ALTO = 1422, 186
MUNDO = 3200                  # lienzo mundo en px (supermuestreo)
MUNDO_M = 11600.0              # metros que abarca el lienzo mundo
ESCALA_MUNDO = MUNDO / MUNDO_M

# Actos (segundos): gancho, problema, voraz, matriz, código, prueba,
# uso/veredicto, leyenda y tarjeta oficial exacta.

_RUTA_FUENTE = "/home/rixuko/.fonts/Montserrat-Variable.ttf"
_RUTA_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
_cache_fuentes = {}


def fuente(tamano, peso="Bold"):
    """Carga Montserrat en tamaño y peso pedidos, con caché.

    Parámetros: tamaño en px y peso («Regular», «SemiBold», «Bold»,
    «ExtraBold»). Devuelve: ImageFont lista para dibujar.
    """
    clave = (tamano, peso)
    if clave not in _cache_fuentes:
        f = ImageFont.truetype(_RUTA_FUENTE, tamano)
        try:
            f.set_variation_by_name(peso)
        except Exception:
            pass
        _cache_fuentes[clave] = f
    return _cache_fuentes[clave]


def fuente_mono(tamano):
    """Carga la fuente monoespaciada del fragmento de código.

    Parámetros: tamaño en px. Devuelve: ImageFont monoespaciada.
    """
    clave = ("mono", tamano)
    if clave not in _cache_fuentes:
        _cache_fuentes[clave] = ImageFont.truetype(_RUTA_MONO, tamano)
    return _cache_fuentes[clave]


def fmt_numero(n):
    """Formatea un entero con espacio como separador de miles.

    Parámetros: número entero. Devuelve: texto, p. ej. «1 493».
    """
    return f"{int(round(n)):,}".replace(",", " ")


def fmt_decimal(x, decimales=2):
    """Formatea un decimal con coma, como se escribe en español.

    Parámetros: valor y decimales. Devuelve: texto, p. ej. «57,42».
    """
    return f"{x:.{decimales}f}".replace(".", ",")


def mezclar(c1, c2, f):
    """Mezcla dos colores RGB en proporción f (0 = c1, 1 = c2).

    Parámetros: colores tupla RGB y factor. Devuelve: tupla RGB.
    """
    f = max(0.0, min(1.0, f))
    return tuple(round(a + (b - a) * f) for a, b in zip(c1, c2))


def suave(a, b, t):
    """Interpola de a a b con suavizado cúbico (ease in-out).

    Parámetros: extremos y t en [0, 1]. Devuelve: valor interpolado.
    """
    t = max(0.0, min(1.0, t))
    return a + (b - a) * (t * t * (3 - 2 * t))


def avance(t, t0, t1):
    """Fracción de avance de t entre t0 y t1, recortada a [0, 1].

    Parámetros: instante y extremos del intervalo. Devuelve: fracción.
    """
    return max(0.0, min(1.0, (t - t0) / (t1 - t0)))


def ancho_texto(dibujo, texto, fnt):
    """Mide el ancho real de un texto con su fuente.

    Parámetros: dibujo, texto y fuente. Devuelve: ancho en px.
    """
    caja = dibujo.textbbox((0, 0), texto, font=fnt)
    return caja[2] - caja[0]


def texto(dibujo, xy, cadena, tamano, color=BLANCO, peso="Bold",
          ancla="mm"):
    """Dibuja texto con ancla PIL («mm» centro, «lm» izquierda…).

    Parámetros: dibujo, posición, cadena, tamaño, color, peso y ancla.
    No devuelve nada; modifica el dibujo en sitio.
    """
    dibujo.text(xy, cadena, font=fuente(tamano, peso), fill=color,
                anchor=ancla)


def pastilla(dibujo, cx, cy, cadena, tamano, color_texto=BLANCO,
             borde=DORADO, relleno=(8, 24, 42, 225), peso="Bold",
             pad_x=22, pad_y=12):
    """Dibuja una etiqueta en pastilla centrada en (cx, cy).

    Parámetros: dibujo, centro, texto, tamaño, colores y rellenos.
    Devuelve: la caja (x0, y0, x1, y1) ocupada, para evitar solapes.
    """
    fnt = fuente(tamano, peso)
    caja = dibujo.textbbox((0, 0), cadena, font=fnt)
    ancho = caja[2] - caja[0] + 2 * pad_x
    alto = caja[3] - caja[1] + 2 * pad_y
    x0, y0 = cx - ancho / 2, cy - alto / 2
    dibujo.rounded_rectangle([x0, y0, x0 + ancho, y0 + alto], radius=alto / 2,
                             fill=relleno, outline=borde, width=3)
    dibujo.text((cx, cy + 2), cadena, font=fnt, fill=color_texto,
                anchor="mm")
    return (x0, y0, x0 + ancho, y0 + alto)


def marcador(dibujo, x, y, color, radio=12):
    """Dibuja un marcador de dato: anillo crema con núcleo de color.

    Parámetros: dibujo, centro, color del núcleo y radio. Sin retorno.
    """
    dibujo.ellipse([x - radio, y - radio, x + radio, y + radio],
                   fill=color, outline=CREMA, width=5)
    r = max(3, radio // 3)
    dibujo.ellipse([x - r, y - r, x + r, y + r], fill=CREMA)



def cargar_logo(alto):
    """Carga el logo v2 circuito dorado escalado a la altura pedida.

    Parámetros: alto en px. Devuelve: imagen RGBA teñida de dorado
    conservando el canal alfa del activo logo-v2.png del repo.
    """
    logo = Image.open(AQUI / "logo-v2.png").convert("RGBA")
    ancho = round(logo.width * alto / logo.height)
    logo = logo.resize((ancho, alto), Image.LANCZOS)
    dorado = Image.new("RGBA", logo.size, DORADO + (255,))
    dorado.putalpha(logo.getchannel("A"))
    return dorado


T_PROBLEMA, T_VORAZ, T_MATRIZ, T_CODIGO = 3, 9, 19, 29
T_OPTIMO, T_PRUEBA, T_VEREDICTO, T_LEYENDA, T_TARJETA = 34, 43, 49.5, 53.5, 57
CORTES = (0, 3, 9, 19, 29, 34, 43, 49.5, 53.5, 57)


class Escena:
    """Conserva la cartografía, las rutas y los resultados del modelo."""

    def __init__(self):
        """Prepara sin argumentos las capas y distancias en km. Sin retorno."""
        m = self.medicion = medir()
        self.datos = cifras(m)
        self.nodos, self.aristas = m["nodos"], m["aristas"]
        self.puntos = m["repartidores"] + m["pedidos"]
        self.v, self.o = m["voraz"], m["optimo"]
        self.c = np.array(m["costo"]) / 1000
        self.vk, self.ok = [self.c[np.arange(8), a] for a in (self.v, self.o)]
        self.vt, self.ot = [costo_total(a, m["costo"]) / 1000 for a in (self.v, self.o)]
        lat0, lon0 = np.mean([np.min([self.nodos[n] for n in self.puntos], axis=0),
                              np.max([self.nodos[n] for n in self.puntos], axis=0)], axis=0)
        self.metros = {
            n: ((lon - lon0) * 111320 * math.cos(math.radians(lat0)),
                (lat - lat0) * 110540)
            for n, (lat, lon) in self.nodos.items()}
        self.fondo = self._fondo()
        self.capa_calles = self._capa_calles()
        self.logo = cargar_logo(118)
        self.tarjeta = Image.open(AQUI / "assets/tarjeta-suscripcion-oficial.png").convert("RGB")
        r = m["reducciones"]
        self.filas = np.array(r["tras_filas"]) / 1000
        self.columnas = np.array(r["tras_columnas"]) / 1000
        # Para cada fila i se impone v[j] - v[o[i]] <= C[i,j] - C[i,o[i]].
        # Relajar las diferencias obtiene potenciales compatibles con el óptimo conocido.
        delta = self.columnas - self.columnas[np.arange(8), self.o, None]
        v = np.zeros(8)
        for _ in range(8):
            v = np.minimum(v, (delta + v[self.o, None]).min(axis=0))
        self.ajuste = delta + v[self.o, None] - v
        assert self.ajuste.min() > -1e-8

    def camara(self, t):
        """Devuelve centro en metros y px/m a los t segundos, con norte fijo."""
        return 48*math.sin(t*.55), 40*math.cos(t*.55), .117 - .006*(1-avance(t, 0, 3))

    def _fondo(self):
        """Crea el fondo degradado azul petróleo con viñeta suave.

        Devuelve: imagen RGB 1080×1920 reutilizable en cada fotograma.
        """
        y = np.linspace(0, 1, ALTO)[:, None]
        x = np.linspace(0, 1, ANCHO)[None, :]
        base = np.zeros((ALTO, ANCHO, 3), dtype=np.float64)
        for i in range(3):
            base[:, :, i] = FONDO[i] * (1 - y) + FONDO_OSCURO[i] * y
        vineta = 1 - 0.35 * (((x - 0.5) * 2) ** 2 + ((y - 0.45) * 2) ** 2) / 2
        return Image.fromarray(
            np.clip(base * vineta[:, :, None], 0, 255).astype(np.uint8))

    def _mundo(self, nodo):
        """Convierte un nodo a píxeles del lienzo mundo.

        Parámetros: id de nodo. Devuelve: (x, y) en el lienzo mundo,
        con el norte arriba.
        """
        mx, my = self.metros[nodo]
        return ((mx + MUNDO_M / 2) * ESCALA_MUNDO,
                (MUNDO_M / 2 - my) * ESCALA_MUNDO)

    def _capa_calles(self):
        """Devuelve la capa RGBA de calles en coordenadas del mundo."""
        capa = Image.new("RGBA", (MUNDO, MUNDO))
        d = ImageDraw.Draw(capa)
        for a, b, lon, *_ in self.aristas:
            d.line([self._mundo(a), self._mundo(b)], CREMA + ((88 if lon > 110 else 56),),
                   width=3 if lon > 110 else 2)
        return capa

    def pantalla(self, nodo, cam):
        """Proyecta un nodo a píxeles de pantalla según la cámara.

        Parámetros: nodo y tupla de cámara. Devuelve: (x, y) absolutos.
        """
        cx, cy, escala = cam
        mx, my = self.metros[nodo]
        return (MAPA_X + MAPA_ANCHO / 2 + (mx - cx) * escala,
                MAPA_Y + MAPA_ALTO / 2 - (my - cy) * escala)

    def _recorte_mundo(self, capa, cam):
        """Recorta una capa mundo con la cámara y la escala al mapa.

        Parámetros: capa RGBA mundo y cámara. Devuelve: imagen RGBA de
        MAPA_ANCHO×MAPA_ALTO lista para pegar en el rectángulo del mapa.
        """
        cx, cy, escala = cam
        centro_x = (cx + MUNDO_M / 2) * ESCALA_MUNDO
        centro_y = (MUNDO_M / 2 - cy) * ESCALA_MUNDO
        ancho_mundo = MAPA_ANCHO / escala * ESCALA_MUNDO
        alto_mundo = MAPA_ALTO / escala * ESCALA_MUNDO
        caja = (centro_x - ancho_mundo / 2, centro_y - alto_mundo / 2,
                centro_x + ancho_mundo / 2, centro_y + alto_mundo / 2)
        return capa.crop([round(v) for v in caja]).resize(
            (MAPA_ANCHO, MAPA_ALTO), Image.BILINEAR)

    def cabecera(self, lienzo):
        """Dibuja la cabecera vino: logo, serie, episodio y pastilla.

        Parámetros: lienzo RGB. Logo v2 dorado desde el fotograma 0,
        «ALGORITMOS EN MORELIA · 10/14» y la pastilla de herramienta
        dentro del marco. No devuelve nada.
        """
        d = ImageDraw.Draw(lienzo, "RGBA")
        for y in range(196):
            d.line([0, y, ANCHO, y],
                   fill=mezclar(VINO, VINO_OSCURO, y / 196))
        d.line([0, 195, ANCHO, 195], fill=DORADO, width=4)
        lienzo.paste(self.logo, (34, 38), self.logo)
        texto(d, (176, 48), "ALGORITMOS EN MORELIA · 10/14", 43, CREMA,
              "ExtraBold", "lm")
        texto(d, (178, 100), "El algoritmo húngaro: quién lleva cada pedido", 34,
              DORADO, "SemiBold", "lm")
        pastilla(d, 812, 154, "Simulado con Python / NumPy", 26, CREMA,
                 borde=DORADO, relleno=(40, 0, 14, 235), peso="SemiBold",
                 pad_x=18, pad_y=8)

    def componer_mapa(self, lienzo, t, arbol=None, atenuar=0.0,
                      referencias=True):
        """Pega el mapa protagonista con cámara, marco y referencias.

        Parámetros: lienzo, instante, capa de árbol opcional y factor
        de atenuación (0–1, para el acto de código). Dibuja también la
        brújula y la barra de escala de 500 m.
        Devuelve: la cámara usada, para proyectar etiquetas encima.
        """
        cam = self.camara(t)
        mapa = Image.new("RGBA", (MAPA_ANCHO, MAPA_ALTO), FONDO + (255,))
        mapa.alpha_composite(self._recorte_mundo(self.capa_calles, cam))
        if arbol is not None:
            mapa.alpha_composite(self._recorte_mundo(arbol, cam))
        if atenuar > 0:
            mapa.alpha_composite(Image.new(
                "RGBA", mapa.size, (4, 14, 26, int(190 * atenuar))))
        mascara = Image.new("L", mapa.size, 0)
        ImageDraw.Draw(mascara).rounded_rectangle(
            [0, 0, MAPA_ANCHO, MAPA_ALTO], radius=30, fill=255)
        lienzo.paste(mapa.convert("RGB"), (MAPA_X, MAPA_Y), mascara)
        d = ImageDraw.Draw(lienzo, "RGBA")
        d.rounded_rectangle([MAPA_X, MAPA_Y, MAPA_X + MAPA_ANCHO,
                             MAPA_Y + MAPA_ALTO], radius=30,
                            outline=DORADO, width=3)
        if not referencias:
            return cam
        # Brújula y barra de escala (500 m reales según la cámara).
        bx, by = MAPA_X + MAPA_ANCHO - 58, MAPA_Y + 66
        d.polygon([(bx, by - 34), (bx - 13, by + 16), (bx + 13, by + 16)],
                  fill=DORADO)
        texto(d, (bx, by + 42), "N", 30, CREMA, "ExtraBold")
        metros_barra = 500 if cam[2] < 0.6 else 200
        largo = metros_barra * cam[2]
        sx, sy = MAPA_X + 44, MAPA_Y + MAPA_ALTO - 42
        d.line([sx, sy, sx + largo, sy], fill=CREMA, width=5)
        d.line([sx, sy - 10, sx, sy + 10], fill=CREMA, width=5)
        d.line([sx + largo, sy - 10, sx + largo, sy + 10], fill=CREMA,
               width=5)
        texto(d, (sx + largo / 2, sy - 30), f"{metros_barra} m", 29, CREMA, "SemiBold")
        return cam

    def panel_inferior(self, lienzo, titulo, lineas, color=DORADO):
        """Panel de regla/veredicto bajo el mapa, sobre la zona segura.

        Parámetros: lienzo, título, lista de líneas y color del título.
        Todo el texto queda por encima de y=1 600 (UI de las apps).
        No devuelve nada.
        """
        d = ImageDraw.Draw(lienzo, "RGBA")
        d.rounded_rectangle([MAPA_X, PANEL_Y, MAPA_X + MAPA_ANCHO,
                             PANEL_Y + PANEL_ALTO], radius=26,
                            fill=(8, 24, 42, 235), outline=color, width=3)
        texto(d, (ANCHO / 2, PANEL_Y + 44), titulo, 46, color, "ExtraBold")
        y = PANEL_Y + 100
        for linea in lineas:
            texto(d, (ANCHO / 2, y), linea, 37, BLANCO, "SemiBold")
            y += 46

    def contadores(self, lienzo, items):
        """Fila de contadores en pastilla sobre la parte baja del mapa.

        Parámetros: lienzo y lista de (texto, color_borde). Las
        pastillas se reparten centradas sin solaparse. Sin retorno.
        """
        d = ImageDraw.Draw(lienzo, "RGBA")
        fnt = fuente(30, "Bold")
        anchos = [ancho_texto(d, s, fnt) + 44 for s, _c in items]
        total = sum(anchos) + 18 * (len(items) - 1)
        x = (ANCHO - total) / 2
        y = MAPA_Y + MAPA_ALTO - 132
        for (cadena, color), ancho in zip(items, anchos):
            pastilla(d, x + ancho / 2, y, cadena, 30, BLANCO, borde=color)
            x += ancho + 18

    def progreso(self, lienzo, fraccion, color):
        """Barra de progreso del acto sobre el borde inferior del mapa.

        Parámetros: lienzo, fracción 0–1 y color. Sin retorno.
        """
        d = ImageDraw.Draw(lienzo, "RGBA")
        x0, x1 = MAPA_X + 30, MAPA_X + MAPA_ANCHO - 30
        y = MAPA_Y + MAPA_ALTO - 24
        d.rounded_rectangle([x0, y, x1, y + 10], radius=5,
                            fill=(40, 62, 84, 255))
        if fraccion > 0:
            d.rounded_rectangle([x0, y, x0 + (x1 - x0) * fraccion, y + 10],
                                radius=5, fill=color + (255,))

    def rutas(self, im, cam, t, asignacion, fracciones, color):
        """Traza en im las rutas según cámara, segundos, destinos, avances y RGB. Sin retorno."""
        luz = Image.new("RGBA", im.size)
        halo = ImageDraw.Draw(luz)
        d = ImageDraw.Draw(im, "RGBA")
        trazos = []
        for i, j in enumerate(asignacion):
            f = fracciones[i]
            if f <= 0:
                continue
            ruta = self.medicion["rutas"][i][j]
            p = np.array([self.pantalla(n, cam) for n in ruta])
            s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            s /= s[-1]

            def punto(u):
                """Devuelve el par de píxeles a la fracción u de la polilínea actual."""
                return tuple(np.interp(u, s, eje) for eje in p.T)

            linea = list(map(tuple, p[s < f])) + [punto(f)]
            fase = f if f < 1 else (t*.43 + i*.37) % 1
            halo.line(linea, color+(195,), 23, joint="curve")
            trazos.append((linea, [punto(fase-k*.009) for k in range(12)]))
        im.paste(color, (0, 0, ANCHO, ALTO), luz.getchannel("A").filter(ImageFilter.GaussianBlur(13)))
        for linea, estela in trazos:
            d.line(linea, FONDO_OSCURO, 16, joint="curve")
            d.line(linea, color, 10, joint="curve")
            for k, (x,y) in reversed(list(enumerate(estela))):
                r = 10-k*.65
                d.ellipse((x-r,y-r,x+r,y+r), BLANCO+(245-19*k,))

    def etiquetas(self, d, cam, activo=None):
        """Añade al dibujo guías según cámara y resalta el par activo opcional. Sin retorno."""
        offsets = [(-89,24),(55,-57),(-67,-47),(-12,-68),(75,20),(10,72),
                   (-75,-30),(76,34),(72,-42),(-80,40),(73,-40),(-73,37),
                   (-71,39),(74,-34),(74,-40),(12,69)]
        for i, (n, (dx, dy)) in enumerate(zip(self.puntos, offsets)):
            x, y = self.pantalla(n, cam)
            c = CIAN if i < 8 else DORADO
            foco = activo and i in activo
            d.line((x,y,x+dx,y+dy), FONDO_OSCURO, 8)
            d.line((x,y,x+dx,y+dy), c, 3)
            if foco:
                d.ellipse((x-24,y-24,x+24,y+24), outline=CORAL, width=4)
            marcador(d, x, y, c, 15)
            pastilla(d, x+dx, y+dy, ("R" if i<8 else "P")+str(i%8+1),
                     32, FONDO_OSCURO if foco else BLANCO, c,
                     c if foco else FONDO_OSCURO, "ExtraBold", 14, 12)

    def ciudad(self, im, t, acto):
        """Compone el mapa y las cifras del acto indicado en im a los t segundos. Sin retorno."""
        cam = self.componer_mapa(im, t, referencias=acto!=8)
        d = ImageDraw.Draw(im,"RGBA")
        a, b = fmt_decimal(self.vt), fmt_decimal(self.ot)
        datos = self.datos
        activo = None
        if acto == 2:
            paso = 8*avance(t,9,17.8)
            i = min(7,int(paso))
            fs = np.clip(paso-np.arange(8),0,1)
            self.rutas(im,cam,t,self.v,fs,CORAL)
            activo = (i,8+self.v[i])
            titulo = f"Voraz   ·   {fmt_decimal(fs @ self.vk)} km"
            etiqueta = f"R{i+1} → P{self.v[i]+1}  ·  {fmt_decimal(self.vk[i])} km"
            if paso == 8:
                etiqueta = f"R8, el último: {fmt_decimal(self.vk[i])} km"
            self.contadores(im,[(etiqueta,CORAL)])
            self.panel_inferior(im,"Voraz",["Cada quien agarra el pedido libre","más cercano… y el último paga el plato."],CORAL)
        elif acto == 1:
            titulo = "¿Qué reparto suma menos?"
            self.contadores(im,[(f"{datos['repartidores']} repartidores",CIAN),
                                (f"{datos['pedidos']} pedidos",DORADO),
                                (fmt_numero(datos['repartos_posibles'])+" repartos posibles",CREMA)])
            self.panel_inferior(im,"Cada repartidor, un pedido.",["¿Qué reparto suma menos kilómetros","por las calles reales?"],CIAN)
        else:
            f = avance(t,0,2.1) if acto==0 else avance(t,34,41)
            self.rutas(im,cam,t,self.o,np.clip(f*1.35-np.arange(8)*.05,0,1),DORADO)
            if acto == 8:
                self.acto_leyenda(im,t)
                return
            if acto == 0:
                titulo = "¿Quién lleva cada pedido?"
                self.contadores(im,[("Repartidores",CIAN),("Pedidos",DORADO)])
                self.panel_inferior(im,"Al final: el reparto más barato,",["medido en km."])
            elif acto == 5:
                total = suave(self.vt,self.ot,f)
                titulo = f"Húngaro   ·   {fmt_decimal(total)} km"
                pastilla(d,540,355,f"Voraz  {a} km",32,CORAL,CORAL)
                self.contadores(im,[(f"Cambian {datos['emparejamientos_que_cambian']} de 8",CIAN),
                                    (f"R8: {fmt_decimal(self.vk[7])} → {fmt_decimal(self.ok[7])} km",DORADO)])
                self.panel_inferior(im,"Nadie decide solo",["El óptimo mira los 8 repartos a la vez.",
                    f"R5 cede: {fmt_decimal(self.vk[4])} → {fmt_decimal(self.ok[4])} km y aun así el total baja."])
            else:
                titulo = f"−{fmt_decimal(datos['ahorro_km'])} km (−{fmt_decimal(datos['ahorro_pct'],1)} %)"
                self.contadores(im,[(s,DORADO) for s in ("Taxis y apps","Cuadrillas","Turnos y tareas")])
                self.panel_inferior(im,f"El mínimo: {b} km.",[f"El voraz gastaba {a} km","en los mismos 8 pedidos."])
        self.etiquetas(d,cam,activo)
        pastilla(d,516,282,titulo,66 if acto==7 else 51,
                 CORAL if acto==2 else DORADO if acto in (5,7) else BLANCO,
                 CORAL if acto==2 else DORADO,FONDO_OSCURO,"ExtraBold",26,18)

    def matriz(self, im, t):
        """Dibuja en im los costos en km y sus reducciones a los t segundos. Sin retorno."""
        d = ImageDraw.Draw(im,"RGBA")
        fase = int(t>=22.3)+int(t>=25.5)
        titulo = ("1 · Cada fila resta su mínimo","2 · Cada columna resta su mínimo",
                  "3 · El reparto óptimo se lee en los ceros")[fase]
        texto(d,(540,281),titulo,42 if fase==2 else 48)
        valores = self.c.copy()
        for i in range(8):
            u = suave(0,1,avance(t,19.8+i*.21,20.35+i*.21))
            valores[i] += u*(self.filas[i]-self.c[i])
        for j in range(8):
            u = suave(0,1,avance(t,22.3+j*.14,22.85+j*.14))
            valores[:,j] += u*(self.columnas[:,j]-self.filas[:,j])
        valores += suave(0,1,avance(t,25.5,26.05))*(self.ajuste-self.columnas)
        texto(d,(107,372),"km",32,CREMA)
        for i in range(8):
            texto(d,(211+i*107,372),f"P{i+1}",36,DORADO)
            y = 467+i*107
            texto(d,(107,y),f"R{i+1}",36,CIAN)
            for j, v in enumerate(valores[i]):
                x = 211+j*107
                cero = abs(v)<1e-7
                color = mezclar(CIAN,CORAL,v/self.c.max())
                fondo = mezclar(FONDO_OSCURO,color,.44)
                if cero:
                    fondo = mezclar(DORADO,CREMA,.23+.19*math.sin(6*t))
                d.rounded_rectangle((x-50,y-50,x+50,y+50),15,fondo)
                texto(d,(x,y),"0" if cero else fmt_decimal(v),44 if cero else 34,
                      FONDO_OSCURO if cero else BLANCO)
                if j==self.o[i] and t>=26.05+i*.31:
                    r = suave(51,42,avance(t,26.05+i*.31,26.28+i*.31))
                    d.ellipse((x-r,y-r,x+r,y+r),outline=FONDO_OSCURO,width=10)
                    d.ellipse((x-r+2,y-r+2,x+r-2,y+r-2),outline=DORADO,width=6)
        nota = ("Distancias viales en kilómetros" if t<19.8 else
                f"{np.count_nonzero(abs(valores)<1e-7)} ceros" if fase<2 else
                "Con pequeños ajustes de potenciales")
        pastilla(d,540,1318,nota,34,BLANCO,DORADO)
        self.panel_inferior(im,"¿Por qué se resta el mínimo?",["Restar el mínimo de cada fila y columna no",
            "cambia qué reparto es el mejor. Lo deja a la vista."])

    def codigo(self, im, t):
        """Resalta en im cada línea y su traducción según t en segundos. Sin retorno."""
        d = ImageDraw.Draw(im,"RGBA")
        texto(d,(540,327),"La receta en 4 líneas",60,CREMA)
        lineas = [
            ("costo[i][j] = distancia_vial(R[i], P[j])","Se mide cada ruta por las calles."),
            ("voraz = cada_quien_el_mas_cercano(costo)","Se toma el pedido libre más cercano."),
            ("optimo = hungaro(costo)  # mínimo exacto","Se minimiza la suma de las distancias."),
            ("ahorro = total(voraz) - total(optimo)","Se restan los kilómetros de ambos totales.")]
        for i,(codigo,detalle) in enumerate(lineas):
            y = 509+i*226
            color = (CIAN,CORAL,DORADO,CREMA)[i]
            foco = int((t-29)/1.25)==i
            d.rounded_rectangle((69,y-91,1011,y+91),24,mezclar(FONDO_OSCURO,color,.13 if foco else .02),
                                color if foco else GRIS_OSCURO,5 if foco else 2)
            d.text((540,y-34),codigo,font=fuente_mono(37),anchor="mm",fill=color)
            texto(d,(540,y+37),detalle,36,BLANCO,"SemiBold")
        self.panel_inferior(im,"Una fila por repartidor",["Cada columna corresponde a un pedido.","Se elige una celda por fila y por columna."],CIAN)

    def prueba(self, im, t):
        """Compara en im las dos series con eje común a los t segundos. Sin retorno."""
        d = ImageDraw.Draw(im,"RGBA")
        texto(d,(540,290),"Kilómetros por repartidor",55,CREMA)
        for k in range(7):
            x = 164+k*121
            d.line((x,414,x,1210),GRIS_OSCURO+(130,),2)
            texto(d,(x,375),fmt_decimal(k,1),31,GRIS)
        texto(d,(962,375),"km",32,CREMA)
        for i in range(8):
            y = 464+i*99
            texto(d,(104,y),f"R{i+1}",36,CIAN)
            u = suave(0,1,avance(t,43+.2*i,44.1+.2*i))
            for dy,c,v in [(-22,CORAL,self.vk[i]),(22,DORADO,self.ok[i])]:
                fin = 164+121*u*v
                if fin>165:
                    d.rounded_rectangle((164,y+dy-12,fin,y+dy+12),11,c)
                pastilla(d,fin+61,y+dy,fmt_decimal(v*u),29,BLANCO,c,FONDO_OSCURO,pad_x=10,pad_y=8)
        self.contadores(im,[(f"Voraz  {fmt_decimal(self.vt)} km",CORAL),
                            (f"Óptimo  {fmt_decimal(self.ot)} km",DORADO)])
        self.panel_inferior(im,"¿Quién recorre menos?",[
            f"R7 pasa de {fmt_decimal(self.vk[6])} a {fmt_decimal(self.ok[6])} km.",
            f"R8 pasa de {fmt_decimal(self.vk[7])} a {fmt_decimal(self.ok[7])} km."])

    def acto_leyenda(self, lienzo, t):
        """Leyenda 53,5–57 s: palabra clave grande sobre banda vino.

        Parámetros: lienzo e instante. Texto canónico completo con ASIGNAR
        destacada en dorado, legible más de 2 s antes de la tarjeta. Sin retorno.
        """
        d = ImageDraw.Draw(lienzo, "RGBA")
        f = avance(t, T_LEYENDA, T_LEYENDA + 0.45)
        y0 = int(suave(820, 675, f))
        d.rounded_rectangle([54, y0, ANCHO - 54, y0 + 560], radius=36,
                            fill=VINO + (242,), outline=DORADO, width=4)
        texto(d, (ANCHO / 2, y0 + 118), "Comenta", 84, BLANCO, "ExtraBold")
        texto(d, (ANCHO / 2, y0 + 252), "ASIGNAR", 143, DORADO, "ExtraBold")
        texto(d, (ANCHO / 2, y0 + 392), "y te compartimos la simulación", 44,
              BLANCO, "SemiBold")
        texto(d, (ANCHO / 2, y0 + 456), "y su código público en GitHub", 44,
              BLANCO, "SemiBold")
        self.panel_inferior(lienzo,"Algoritmo húngaro",["Se minimiza la distancia total","con un pedido por repartidor."])

    def fotograma(self, t):
        """Devuelve la imagen RGB al instante t en segundos, sin estado temporal."""
        if t>=T_TARJETA:
            return self.tarjeta.copy()
        acto = int(np.searchsorted(CORTES,t,side="right"))-1
        im = self.fondo.copy()
        self.cabecera(im)
        if acto in (3,4,6):
            self.componer_mapa(im,t,atenuar=1,referencias=False)
            {3:self.matriz,4:self.codigo,6:self.prueba}[acto](im,t)
        else:
            self.ciudad(im,t,acto)
        inicio, fin = CORTES[acto:acto+2]
        self.progreso(im,avance(t,inicio,fin),CORAL if acto==2 else DORADO)
        if acto:
            alfa = int(suave(170,0,avance(t,inicio,inicio+.25)))
            ImageDraw.Draw(im,"RGBA").rectangle((0,198,1080,1920),FONDO_OSCURO+(alfa,))
        return im

def eventos_wav(ruta):
    """Genera el sonido de eventos sintetizado (no es la pista musical).

    Parámetros: ruta de salida .wav. Clics suaves al cambiar de acto,
    notas por ruta y por celda seleccionada
    y acorde de cierre; todo muy por debajo de la
    música. Devuelve: la ruta escrita.
    """
    sr = 48000
    audio = np.zeros(int(DURACION * sr), dtype=np.float64)

    def tono(t0, frecuencia, duracion, ganancia):
        """Suma al audio un tono con inicio y duración en s, frecuencia en Hz y ganancia lineal. Sin retorno."""
        n = int(duracion * sr)
        inicio = int(t0 * sr)
        if inicio >= len(audio):
            return
        tt = np.arange(n) / sr
        envolvente = np.exp(-tt * 14) * np.minimum(1, tt * 220)
        audio[inicio:inicio + n] += (
            ganancia * envolvente * np.sin(2 * np.pi * frecuencia * tt))

    for corte in CORTES[1:-1]:
        tono(corte,880,.16,.05)
    for i in range(8):
        tono(9+i*1.1,330*2**(i/8),.15,.028)
        tono(26.05+i*.31,660*2**(i/8),.12,.02)
        tono(34+i*.95,440*2**(i/8),.15,.028)
    for frecuencia in (523.25, 659.25, 783.99):  # Acorde del veredicto.
        tono(T_VEREDICTO + 0.1, frecuencia, 1.4, 0.045)
    tono(T_TARJETA - 0.05, 1046.5, 0.8, 0.04)
    pcm = np.clip(audio, -1, 1)
    datos = (pcm * 32767).astype("<i2")
    import wave
    with wave.open(str(ruta), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sr)
        wav.writeframes(datos.tobytes())
    return ruta


def renderizar(escena):
    """Renderiza los 1 800 fotogramas y codifica el MP4 con audio.

    Parámetros: escena preparada. Mezcla la música de assets/ con el
    sonido de eventos y normaliza a −14 LUFS con loudnorm; guarda
    también la portada (fotograma del veredicto). Devuelve: ruta MP4.
    """
    musica = AQUI / "assets" / "musica-ace-step.mp3"
    if not musica.exists():
        raise FileNotFoundError(f"falta la música: {musica}")
    eventos = eventos_wav(AQUI / "assets" / "eventos.wav")
    proceso = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{ANCHO}x{ALTO}", "-r", str(FPS), "-i", "-",
         "-i", str(musica), "-i", str(eventos),
         "-filter_complex",
         "[1:a]atrim=0:60,afade=t=out:st=57.4:d=2.6[mus];"
         "[2:a]volume=0.9[ev];"
         "[mus][ev]amix=inputs=2:duration=first:dropout_transition=0,"
         "loudnorm=I=-14:TP=-1.5:LRA=11[a]",
         "-map", "0:v", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "17",
         "-threads", "4", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
         "-t", str(DURACION), str(SALIDA)],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    portada = None
    total = int(DURACION * FPS)
    for fotograma in range(total):
        t = fotograma / FPS
        imagen = escena.fotograma(t)
        if portada is None and t >= 51:
            portada = imagen.copy()
        proceso.stdin.write(imagen.tobytes())
        if fotograma % 300 == 0:
            print(f"fotograma {fotograma}/{total} (t={t:.1f} s)",
                  flush=True)
    proceso.stdin.close()
    proceso.wait()
    if proceso.returncode != 0:
        raise RuntimeError(f"ffmpeg salió con código {proceso.returncode}")
    normalizar_lufs(SALIDA)
    if portada is not None:
        portada.save(AQUI / f"{SLUG}-portada.png")
    print(f"vídeo: {SALIDA} ({SALIDA.stat().st_size / 1e6:.1f} MB)")
    return SALIDA


def normalizar_lufs(ruta):
    """Ajusta el audio a −14 LUFS integrados midiendo y corrigiendo.

    Parámetros: ruta del MP4 ya codificado. Mide con loudnorm en modo
    análisis y, si se desvía más de 0,3 LU, re-codifica solo el audio
    con la ganancia exacta (el vídeo se copia sin tocar). Sin retorno.
    """
    import json as _json
    analisis = subprocess.run(
        ["ffmpeg", "-i", str(ruta), "-vn", "-af",
         "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
         "-f", "null", "-"], capture_output=True, text=True)
    texto_salida = analisis.stderr
    inicio = texto_salida.rfind("{")
    medido = _json.loads(texto_salida[inicio:texto_salida.rfind("}") + 1])
    ganancia = -14.0 - float(medido["input_i"])
    print(f"LUFS medido {medido['input_i']}, corrección {ganancia:+.2f} dB")
    if abs(ganancia) <= 0.3:
        return
    temporal = ruta.with_suffix(".tmp.mp4")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(ruta),
         "-c:v", "copy", "-af", f"volume={ganancia:.2f}dB",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(temporal)],
        check=True)
    temporal.replace(ruta)


def mosaico():
    """Extrae fotogramas del MP4 y arma el mosaico de verificación.

    Sin parámetros. Toma 12 instantes repartidos (gancho, problema,
    voraz, matriz, código, prueba, veredicto, leyenda y tarjeta) y los
    compone en una rejilla 4×3 legible. Devuelve: ruta del mosaico.
    """
    instantes = [1.5, 4.5, 14, 18.5, 24, 28.7, 31.5, 38, 46, 51,
                 55, 58.5]
    mini_ancho, mini_alto = 360, 640
    rejilla = Image.new("RGB", (mini_ancho * 4, mini_alto * 3), CARBON)
    for i, t in enumerate(instantes):
        temporal = AQUI / f".mosaico-{i}.png"
        subprocess.run(
            ["ffmpeg", "-y", "-ss", str(t), "-i", str(SALIDA),
             "-frames:v", "1", str(temporal)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        mini = Image.open(temporal).resize((mini_ancho, mini_alto),
                                           Image.LANCZOS)
        d = ImageDraw.Draw(mini)
        d.rectangle([0, 0, 118, 44], fill=(0, 0, 0))
        d.text((12, 8), f"t={t:.1f} s", font=fuente(28, "Bold"), fill=CREMA)
        rejilla.paste(mini, ((i % 4) * mini_ancho, (i // 4) * mini_alto))
        temporal.unlink()
    ruta = AQUI / f"{SLUG}-mosaico.png"
    rejilla.save(ruta)
    print(f"mosaico: {ruta}")
    return ruta


def main():
    """Lee los argumentos de consola y escribe previas o vídeo y mosaico. Sin retorno."""
    escena = Escena()
    print("cifras:", escena.datos)
    if len(sys.argv) > 1 and sys.argv[1] == "--previas":
        for cadena in sys.argv[2].split(","):
            t = float(cadena)
            ruta = AQUI / f"previa-{t:.1f}.png"
            escena.fotograma(t).save(ruta)
            print(f"previa t={t}: {ruta}")
        return
    renderizar(escena)
    mosaico()


if __name__ == "__main__":
    main()
