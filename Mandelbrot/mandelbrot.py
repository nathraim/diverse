
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from numba import njit, prange


# ============================================================
# 1. Calcul de l'ensemble de Mandelbrot
# ============================================================

@njit(parallel=True, cache=True)
def mandelbrot(xmin, xmax, ymin, ymax, nx, ny, max_iter):

    image = np.empty((ny, nx), dtype=np.float64)

    dx = (xmax - xmin) / nx
    dy = (ymax - ymin) / ny

    for j in prange(ny):
        ci = ymin + (j + 0.5) * dy

        for i in range(nx):
            cr = xmin + (i + 0.5) * dx

            # Test rapide : cardioïde principale
            q = (cr - 0.25)**2 + ci**2

            if q * (q + cr - 0.25) <= 0.25 * ci**2:
                image[j, i] = -1
                continue

            # Test rapide : bulbe de période 2
            if (cr + 1)**2 + ci**2 <= 0.0625:
                image[j, i] = -1
                continue

            # Itération z(n+1) = z(n)^2 + c
            zr = 0.0
            zi = 0.0
            n = 0

            while zr*zr + zi*zi <= 4.0 and n < max_iter:
                zr_new = zr*zr - zi*zi + cr
                zi = 2*zr*zi + ci
                zr = zr_new
                n += 1

            if n == max_iter:
                # Point considéré comme appartenant à l'ensemble
                image[j, i] = -1
            else:
                # Coloration lissée
                r2 = zr*zr + zi*zi
                image[j, i] = (
                    n + 1 - np.log(np.log(np.sqrt(r2))) / np.log(2)
                )

    return image


# ============================================================
# 2. Paramètres de l'affichage
# ============================================================

NX = 900
NY = 700

BASE_ITER = 250

ZOOM_FACTOR = 1.4

# Zone initiale
xmin, xmax = -2.5, 1.0
ymin, ymax = -1.35, 1.35


# ============================================================
# 3. Palette de couleurs
# ============================================================

colors = [
    "#16051f",
    "#31004d",
    "#6500a3",
    "#a020c0",
    "#df4bc8",
    "#f18bce",
    "#f5c5e8"
]

mandel_cmap = LinearSegmentedColormap.from_list(
    "mandel_violet", colors, N=512
)

# Les points appartenant à l'ensemble seront noirs
mandel_cmap.set_under("#000000")


# ============================================================
# 4. Fonction de calcul et d'affichage
# ============================================================

def calculate():

    zoom = 3.5 / (xmax - xmin)

    # On augmente le nombre d'itérations avec le zoom
    max_iter = int(BASE_ITER + 100 * np.log10(max(1, zoom)))
    max_iter = min(max_iter, 5000)

    print(f"Zoom : {zoom:.2f} | Itérations : {max_iter}")

    image = mandelbrot(
        xmin, xmax, ymin, ymax,
        NX, NY, max_iter
    )

    return image, max_iter


def update():

    image, max_iter = calculate()

    im.set_data(image)
    im.set_extent((xmin, xmax, ymin, ymax))

    # La normalisation suit le nombre d'itérations
    im.set_norm(
        Normalize(vmin=0, vmax=max_iter, clip=False)
    )

    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    fig.canvas.draw_idle()


# ============================================================
# 5. Initialisation de la figure
# ============================================================

fig, ax = plt.subplots(figsize=(10, 8))

image, max_iter = calculate()

im = ax.imshow(
    image,
    extent=(xmin, xmax, ymin, ymax),
    origin="lower",
    cmap=mandel_cmap,
    norm=Normalize(vmin=0, vmax=max_iter, clip=False),
    interpolation="nearest",
    aspect="auto"
)

ax.set_xlim(xmin, xmax)
ax.set_ylim(ymin, ymax)

ax.set_title(
    "Mandelbrot — molette : zoom | clic gauche : déplacement"
)

ax.set_xticks([])
ax.set_yticks([])

plt.tight_layout()


# ============================================================
# 6. Zoom avec la molette
# ============================================================

def on_scroll(event):

    global xmin, xmax, ymin, ymax

    if event.inaxes != ax:
        return

    if event.xdata is None or event.ydata is None:
        return

    # Centre du zoom : position de la souris
    xcenter = event.xdata
    ycenter = event.ydata

    if event.button == "up":
        factor = 1 / ZOOM_FACTOR
    elif event.button == "down":
        factor = ZOOM_FACTOR
    else:
        return

    # Nouvelle largeur et hauteur
    width = (xmax - xmin) * factor
    height = (ymax - ymin) * factor

    # Le point sous la souris reste à la même position
    relx = (xcenter - xmin) / (xmax - xmin)
    rely = (ycenter - ymin) / (ymax - ymin)

    xmin = xcenter - relx * width
    xmax = xmin + width

    ymin = ycenter - rely * height
    ymax = ymin + height

    update()


# ============================================================
# 7. Déplacement par glisser-déposer
# ============================================================

drag_start = None


def on_press(event):

    global drag_start

    if event.inaxes != ax or event.button != 1:
        return

    if event.xdata is None or event.ydata is None:
        return

    drag_start = (event.xdata, event.ydata)


def on_release(event):

    global drag_start
    drag_start = None


def on_motion(event):

    global xmin, xmax, ymin, ymax, drag_start

    if drag_start is None:
        return

    if event.inaxes != ax:
        return

    if event.xdata is None or event.ydata is None:
        return

    x_start, y_start = drag_start

    # Sens inverse : le dessin suit le mouvement de la souris
    dx = x_start - event.xdata
    dy = y_start - event.ydata

    xmin += dx
    xmax += dx
    ymin += dy
    ymax += dy

    # On actualise le point de départ pour le mouvement suivant
    drag_start = (event.xdata, event.ydata)

    update()


# ============================================================
# 8. Connexion des événements
# ============================================================

fig.canvas.mpl_connect("scroll_event", on_scroll)
fig.canvas.mpl_connect("button_press_event", on_press)
fig.canvas.mpl_connect("button_release_event", on_release)
fig.canvas.mpl_connect("motion_notify_event", on_motion)


# ============================================================
# 9. Affichage
# ============================================================

plt.show()
