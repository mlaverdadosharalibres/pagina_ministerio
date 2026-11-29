-- Solo datos públicos. Multimedia: rutas/URL, nunca BLOB.
CREATE TABLE IF NOT EXISTS configuracion (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    url_sitio TEXT NOT NULL DEFAULT '',
    publicado INTEGER NOT NULL DEFAULT 0 CHECK (publicado IN (0,1)),
    descripcion TEXT NOT NULL CHECK (length(trim(descripcion)) > 0)
);
CREATE TABLE IF NOT EXISTS iglesia (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0),
    nombre_corto TEXT NOT NULL,
    lema TEXT NOT NULL,
    referencia TEXT NOT NULL,
    identidad TEXT NOT NULL,
    presentacion_archivo TEXT NOT NULL DEFAULT 'content/nosotros.md',
    historia_archivo TEXT NOT NULL DEFAULT 'content/historia.md',
    mision_archivo TEXT NOT NULL DEFAULT 'content/mision.md',
    vision_archivo TEXT NOT NULL DEFAULT 'content/vision.md',
    contacto_texto TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS declaracion_fe (
    id INTEGER PRIMARY KEY,
    titulo TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
    archivo TEXT NOT NULL UNIQUE,
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS paises (
    id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(id)) > 0),
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0),
    ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0,1)),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS congregaciones (
    id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(id)) > 0),
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0),
    pais_id TEXT NOT NULL REFERENCES paises(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    region TEXT NOT NULL DEFAULT '',
    ciudad TEXT NOT NULL DEFAULT '',
    direccion TEXT NOT NULL DEFAULT '',
    pastor_texto TEXT NOT NULL DEFAULT '',
    descripcion TEXT NOT NULL CHECK (length(trim(descripcion)) > 0),
    foto TEXT NOT NULL DEFAULT '',
    mapa TEXT NOT NULL DEFAULT '',
    ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0,1)),
    activa INTEGER NOT NULL DEFAULT 1 CHECK (activa IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS congregaciones_pais ON congregaciones(pais_id);
CREATE TABLE IF NOT EXISTS pastores (
    id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(id)) > 0),
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0),
    cargo TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    foto TEXT NOT NULL DEFAULT '',
    ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0,1)),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS pastores_congregaciones (
    pastor_id TEXT NOT NULL REFERENCES pastores(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    congregacion_id TEXT NOT NULL REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    cargo_local TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (pastor_id, congregacion_id)
);
CREATE TABLE IF NOT EXISTS ministerios (
    id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(id)) > 0),
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0),
    descripcion TEXT NOT NULL,
    foto TEXT NOT NULL DEFAULT '',
    ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0,1)),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS ministerios_congregaciones (
    ministerio_id TEXT NOT NULL REFERENCES ministerios(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    congregacion_id TEXT NOT NULL REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    PRIMARY KEY (ministerio_id, congregacion_id)
);
CREATE TABLE IF NOT EXISTS horarios (
    id INTEGER PRIMARY KEY,
    congregacion_id TEXT NOT NULL REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    dia TEXT NOT NULL CHECK (length(trim(dia)) > 0),
    hora TEXT NOT NULL DEFAULT '' CHECK (hora = '' OR (length(hora)=5 AND hora GLOB '[0-2][0-9]:[0-5][0-9]')),
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0,
    UNIQUE (congregacion_id, dia, hora, nombre)
);
CREATE TABLE IF NOT EXISTS contactos (
    id INTEGER PRIMARY KEY,
    congregacion_id TEXT REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    tipo TEXT NOT NULL CHECK (tipo IN ('correo','telefono','whatsapp')),
    valor TEXT NOT NULL CHECK (length(trim(valor)) > 0)
);
CREATE UNIQUE INDEX IF NOT EXISTS contacto_por_tipo ON contactos(ifnull(congregacion_id,''), tipo);
CREATE TABLE IF NOT EXISTS redes_sociales (
    id INTEGER PRIMARY KEY,
    congregacion_id TEXT REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    nombre TEXT NOT NULL CHECK (length(trim(nombre)) > 0),
    url TEXT NOT NULL CHECK (length(trim(url)) > 0),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS predicaciones (
    id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(id)) > 0),
    titulo TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
    predicador TEXT NOT NULL,
    pastor_id TEXT REFERENCES pastores(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    congregacion_id TEXT NOT NULL REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    fecha TEXT NOT NULL DEFAULT '' CHECK (fecha = '' OR (length(fecha)=10 AND fecha GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]')),
    texto_biblico TEXT NOT NULL,
    descripcion TEXT NOT NULL,
    audio TEXT NOT NULL DEFAULT '',
    youtube TEXT NOT NULL DEFAULT '',
    categoria TEXT NOT NULL,
    ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0,1)),
    publicado INTEGER NOT NULL DEFAULT 1 CHECK (publicado IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS predicaciones_congregacion_fecha ON predicaciones(congregacion_id, fecha);
CREATE TABLE IF NOT EXISTS actividades (
    id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(id)) > 0),
    titulo TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
    congregacion_id TEXT NOT NULL REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    fecha TEXT NOT NULL DEFAULT '' CHECK (fecha = '' OR (length(fecha)=10 AND fecha GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]')),
    hora TEXT NOT NULL DEFAULT '' CHECK (hora = '' OR (length(hora)=5 AND hora GLOB '[0-2][0-9]:[0-5][0-9]')),
    descripcion TEXT NOT NULL,
    foto TEXT NOT NULL DEFAULT '',
    ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0,1)),
    publicada INTEGER NOT NULL DEFAULT 1 CHECK (publicada IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS actividades_congregacion_fecha ON actividades(congregacion_id, fecha);
CREATE TABLE IF NOT EXISTS galeria (
    id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(id)) > 0),
    titulo TEXT NOT NULL CHECK (length(trim(titulo)) > 0),
    congregacion_id TEXT NOT NULL REFERENCES congregaciones(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    foto TEXT NOT NULL CHECK (length(trim(foto)) > 0),
    alt TEXT NOT NULL CHECK (length(trim(alt)) > 0),
    descripcion TEXT NOT NULL,
    ejemplo INTEGER NOT NULL DEFAULT 0 CHECK (ejemplo IN (0,1)),
    publicada INTEGER NOT NULL DEFAULT 1 CHECK (publicada IN (0,1)),
    orden INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS migraciones (
    id TEXT PRIMARY KEY NOT NULL,
    sha256 TEXT NOT NULL,
    fecha TEXT NOT NULL,
    respaldo TEXT NOT NULL
);
