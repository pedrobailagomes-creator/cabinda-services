

"""
╔══════════════════════════════════════════════════════════════════╗
║          CABINDA SERVICES v2.0 - Marketplace de Serviços        ║
║          Desktop + Web | Com suporte a imagens                  ║
╚══════════════════════════════════════════════════════════════════╝

INSTALAÇÃO:
    pip install customtkinter pillow flask flask-cors

COMO USAR:
    python app_cabinda.py           → abre o app desktop
    python app_cabinda.py --web     → inicia servidor web (porta 5000)
    python app_cabinda.py --both    → abre desktop + servidor web
"""

import sys
import os
import base64
import io
import hashlib
import sqlite3
import threading
from datetime import datetime
from typing import Tuple, Union, Dict, List

# ──────────────────────────────────────────────
#  BANCO DE DADOS
# ──────────────────────────────────────────────
DB_PATH = "cabinda_services.db"

def iniciar_banco():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            nome        TEXT NOT NULL,
            email       TEXT UNIQUE NOT NULL,
            telefone    TEXT,
            tipo        TEXT NOT NULL,
            senha_hash  TEXT NOT NULL,
            foto_perfil TEXT,
            bio         TEXT,
            criado_em   TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS servicos (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            prestador_id INTEGER NOT NULL,
            titulo       TEXT NOT NULL,
            descricao    TEXT,
            categoria    TEXT,
            preco        TEXT,
            foto1        TEXT,
            foto2        TEXT,
            foto3        TEXT,
            criado_em    TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (prestador_id) REFERENCES usuarios(id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS avaliacoes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            servico_id  INTEGER,
            cliente_id  INTEGER,
            nota        INTEGER,
            comentario  TEXT,
            criado_em   TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (servico_id) REFERENCES servicos(id),
            FOREIGN KEY (cliente_id) REFERENCES usuarios(id)
        )
    """)

    conn.commit()
    conn.close()

def hash_senha(senha: str) -> str:
    return hashlib.sha256(senha.encode()).hexdigest()

def img_para_base64(caminho: str) -> str:
    """Converte imagem de disco para base64."""
    with open(caminho, "rb") as f:
        return base64.b64encode(f.read()).decode()

def registrar_usuario(nome, email, telefone, tipo, senha, foto_b64=None, bio="") -> Tuple[bool, str]:
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute(
            "INSERT INTO usuarios (nome, email, telefone, tipo, senha_hash, foto_perfil, bio) VALUES (?,?,?,?,?,?,?)",
            (nome, email, telefone, tipo, hash_senha(senha), foto_b64, bio)
        )
        conn.commit()
        conn.close()
        return True, "Cadastro realizado com sucesso!"
    except sqlite3.IntegrityError:
        return False, "Este e-mail já está cadastrado."
    except Exception as e:
        return False, str(e)

def login_usuario(email, senha) -> Tuple[bool, Union[Dict, str]]:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id,nome,email,telefone,tipo,foto_perfil,bio FROM usuarios WHERE email=? AND senha_hash=?",
              (email, hash_senha(senha)))
    row = c.fetchone()
    conn.close()
    if row:
        return True, {"id": row[0], "nome": row[1], "email": row[2],
                      "telefone": row[3], "tipo": row[4],
                      "foto_perfil": row[5], "bio": row[6]}
    return False, "E-mail ou senha incorretos."

def listar_servicos(filtro="") -> List:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    query = """
        SELECT s.id, u.nome, s.titulo, s.descricao, s.categoria, s.preco,
               COALESCE(AVG(a.nota),0) as media, COUNT(a.id) as total_av,
               u.foto_perfil, s.foto1
        FROM servicos s
        JOIN usuarios u ON u.id = s.prestador_id
        LEFT JOIN avaliacoes a ON a.servico_id = s.id
        WHERE s.titulo LIKE ? OR s.categoria LIKE ?
        GROUP BY s.id
        ORDER BY media DESC
    """
    termo = f"%{filtro}%"
    c.execute(query, (termo, termo))
    rows = c.fetchall()
    conn.close()
    return rows

def adicionar_servico(prestador_id, titulo, descricao, categoria, preco,
                      foto1=None, foto2=None, foto3=None) -> Tuple[bool, str]:
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute(
            "INSERT INTO servicos (prestador_id, titulo, descricao, categoria, preco, foto1, foto2, foto3) VALUES (?,?,?,?,?,?,?,?)",
            (prestador_id, titulo, descricao, categoria, preco, foto1, foto2, foto3)
        )
        conn.commit()
        conn.close()
        return True, "Serviço publicado com sucesso!"
    except Exception as e:
        return False, str(e)

def avaliar_servico(servico_id, cliente_id, nota, comentario) -> Tuple[bool, str]:
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute(
            "INSERT INTO avaliacoes (servico_id, cliente_id, nota, comentario) VALUES (?,?,?,?)",
            (servico_id, cliente_id, nota, comentario)
        )
        conn.commit()
        conn.close()
        return True, "Avaliação enviada!"
    except Exception as e:
        return False, str(e)

def meus_servicos(prestador_id) -> List:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, titulo, categoria, preco, foto1 FROM servicos WHERE prestador_id=?",
              (prestador_id,))
    rows = c.fetchall()
    conn.close()
    return rows

def deletar_servico(servico_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM servicos WHERE id=?", (servico_id,))
    conn.commit()
    conn.close()

def estatisticas() -> Dict:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM usuarios WHERE tipo='cliente'")
    clientes = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM usuarios WHERE tipo='prestador'")
    prestadores = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM servicos")
    servicos = c.fetchone()[0]
    conn.close()
    return {"clientes": clientes, "prestadores": prestadores, "servicos": servicos}


# ══════════════════════════════════════════════
#  FLASK API (modo web)
# ══════════════════════════════════════════════
def iniciar_flask():
    try:
        from flask import Flask, request, jsonify, send_from_directory
        from flask_cors import CORS
    except ImportError:
        print("Flask não instalado. Execute: pip install flask flask-cors")
        return

    flask_app = Flask(__name__, static_folder="web")
    CORS(flask_app)

    @flask_app.route("/")
    def index():
        return send_from_directory("web", "index.html")

    @flask_app.route("/api/registrar", methods=["POST"])
    def api_registrar():
        d = request.json
        ok, msg = registrar_usuario(d["nome"], d["email"], d["telefone"],
                                    d["tipo"], d["senha"],
                                    d.get("foto_perfil"), d.get("bio", ""))
        return jsonify({"ok": ok, "msg": msg})

    @flask_app.route("/api/login", methods=["POST"])
    def api_login():
        d = request.json
        ok, res = login_usuario(d["email"], d["senha"])
        return jsonify({"ok": ok, "data": res if ok else None, "msg": res if not ok else ""})

    @flask_app.route("/api/servicos")
    def api_servicos():
        filtro = request.args.get("q", "")
        rows = listar_servicos(filtro)
        keys = ["id","prestador","titulo","descricao","categoria","preco",
                "media","total_av","foto_perfil","foto1"]
        return jsonify([dict(zip(keys, r)) for r in rows])

    @flask_app.route("/api/servicos", methods=["POST"])
    def api_adicionar_servico():
        d = request.json
        ok, msg = adicionar_servico(d["prestador_id"], d["titulo"], d["descricao"],
                                    d["categoria"], d["preco"],
                                    d.get("foto1"), d.get("foto2"), d.get("foto3"))
        return jsonify({"ok": ok, "msg": msg})

    @flask_app.route("/api/avaliar", methods=["POST"])
    def api_avaliar():
        d = request.json
        ok, msg = avaliar_servico(d["servico_id"], d["cliente_id"], d["nota"], d["comentario"])
        return jsonify({"ok": ok, "msg": msg})

    @flask_app.route("/api/stats")
    def api_stats():
        return jsonify(estatisticas())

    print("\n🌐 Servidor web iniciado em http://localhost:5000\n")
    flask_app.run(host="0.0.0.0", port=5000, debug=False)


# ══════════════════════════════════════════════
#  APP DESKTOP (customtkinter)
# ══════════════════════════════════════════════
COLORS = {
    "bg_dark":       "#080C18",
    "bg_card":       "#0F1623",
    "bg_input":      "#1A2235",
    "accent":        "#F59E0B",
    "accent2":       "#EF4444",
    "accent3":       "#10B981",
    "accent4":       "#3B82F6",
    "text_primary":  "#F1F5F9",
    "text_secondary":"#64748B",
    "border":        "#1E2D45",
    "overlay":       "#00000088",
}

def iniciar_desktop():
    import customtkinter as ctk
    from tkinter import messagebox, StringVar, filedialog
    from PIL import Image, ImageDraw, ImageTk, ImageFilter

    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

    # ── Helpers de imagem ────────────────────
    def b64_para_ctk(b64_str, size=(60, 60), circular=False):
        """Converte base64 para CTkImage."""
        try:
            data = base64.b64decode(b64_str)
            img = Image.open(io.BytesIO(data)).convert("RGBA")
            img = img.resize(size, Image.LANCZOS)
            if circular:
                mask = Image.new("L", size, 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0) + size, fill=255)
                img.putalpha(mask)
            return ctk.CTkImage(light_image=img, dark_image=img, size=size)
        except Exception:
            return None

    def placeholder_img(size=(60, 60), texto="?", cor="#1A2235"):
        """Cria imagem placeholder colorida."""
        img = Image.new("RGBA", size, cor)
        draw = ImageDraw.Draw(img)
        draw.ellipse((0, 0) + size, fill=cor)
        return ctk.CTkImage(light_image=img, dark_image=img, size=size)

    def escolher_imagem(max_kb=500):
        """Abre diálogo e retorna base64 da imagem escolhida."""
        path = filedialog.askopenfilename(
            title="Escolher imagem",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp")]
        )
        if not path:
            return None
        try:
            img = Image.open(path).convert("RGB")
            img.thumbnail((800, 800), Image.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=75)
            return base64.b64encode(buf.getvalue()).decode()
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível carregar a imagem:\n{e}")
            return None

    def estrelas(nota: float) -> str:
        cheia = int(round(nota))
        return "★" * cheia + "☆" * (5 - cheia)

    # ── Componentes UI ───────────────────────
    def label_titulo(parent, text, size=22, color=COLORS["accent"]):
        return ctk.CTkLabel(parent, text=text,
                            font=("Georgia", size, "bold"), text_color=color)

    def label_sub(parent, text, size=12):
        return ctk.CTkLabel(parent, text=text,
                            font=("Helvetica", size), text_color=COLORS["text_secondary"])

    def campo(parent, placeholder, show=None, width=320):
        return ctk.CTkEntry(parent, placeholder_text=placeholder,
                            width=width, height=40, corner_radius=8,
                            fg_color=COLORS["bg_input"],
                            border_color=COLORS["border"],
                            text_color=COLORS["text_primary"],
                            placeholder_text_color=COLORS["text_secondary"],
                            show=show, font=("Helvetica", 13))

    def botao(parent, text, command, color=COLORS["accent"],
              width=300, fg="#0F1623", height=42):
        return ctk.CTkButton(parent, text=text, command=command,
                             width=width, height=height, corner_radius=8,
                             fg_color=color, hover_color="#D97706",
                             text_color=fg, font=("Helvetica", 13, "bold"))

    def separador(parent):
        return ctk.CTkFrame(parent, height=1, fg_color=COLORS["border"])

    def card(parent, **kw):
        return ctk.CTkFrame(parent, fg_color=COLORS["bg_card"],
                            corner_radius=12, border_width=1,
                            border_color=COLORS["border"], **kw)

    # ── TELA DE LOGIN ────────────────────────
    class TelaAuth(ctk.CTkFrame):
        def __init__(self, master, on_login):
            super().__init__(master, fg_color=COLORS["bg_dark"])
            self.on_login = on_login
            self.foto_b64 = None
            self.foto_preview = None
            self._build()

        def _build(self):
            # Painel esquerdo — fundo decorativo
            left = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], width=340, corner_radius=0)
            left.pack(side="left", fill="y")
            left.pack_propagate(False)

            ctk.CTkLabel(left, text="🇦🇴", font=("Helvetica", 64)).pack(pady=(80, 10))
            label_titulo(left, "CABINDA", size=32).pack()
            label_titulo(left, "SERVICES", size=32, color=COLORS["text_primary"]).pack()
            label_sub(left, "O marketplace de serviços\nda sua cidade", size=13).pack(pady=12)

            separador(left).pack(fill="x", padx=30, pady=20)

            for txt in ["✅ Encontre prestadores", "⭐ Avalie serviços", "📱 Acesse online"]:
                ctk.CTkLabel(left, text=txt, font=("Helvetica", 12),
                             text_color=COLORS["text_secondary"]).pack(pady=3)

            # Stats ao vivo
            st = estatisticas()
            info = ctk.CTkFrame(left, fg_color=COLORS["bg_input"], corner_radius=10)
            info.pack(fill="x", padx=24, pady=30)
            for titulo, val, cor in [
                (f"{st['servicos']} Serviços", "publicados", COLORS["accent"]),
                (f"{st['prestadores']} Prestadores", "cadastrados", COLORS["accent3"]),
            ]:
                ctk.CTkLabel(info, text=titulo, font=("Georgia", 16, "bold"),
                             text_color=cor).pack(pady=(10, 0))
                ctk.CTkLabel(info, text=val, font=("Helvetica", 11),
                             text_color=COLORS["text_secondary"]).pack(pady=(0, 6))

            # Painel direito — formulário
            self.right = ctk.CTkScrollableFrame(self, fg_color=COLORS["bg_dark"],
                                                scrollbar_button_color=COLORS["border"])
            self.right.pack(side="left", fill="both", expand=True)
            self.frm = card(self.right)
            self.frm.pack(pady=40, padx=50, fill="x")
            self._build_login()

        def _limpar(self):
            for w in self.frm.winfo_children():
                w.destroy()

        def _build_login(self):
            self._limpar()
            f = self.frm

            label_titulo(f, "Entrar na conta", size=20,
                         color=COLORS["text_primary"]).pack(pady=(28, 4))
            label_sub(f, "Bem-vindo de volta!").pack(pady=(0, 20))

            self.e_email = campo(f, "E-mail")
            self.e_email.pack(pady=6, padx=30)
            self.e_senha = campo(f, "Senha", show="•")
            self.e_senha.pack(pady=6, padx=30)

            botao(f, "ENTRAR →", self._fazer_login).pack(pady=(20, 8), padx=30)
            separador(f).pack(fill="x", padx=30, pady=10)

            ctk.CTkLabel(f, text="Não tem conta?",
                         text_color=COLORS["text_secondary"],
                         font=("Helvetica", 12)).pack()
            ctk.CTkButton(f, text="Cadastrar agora →",
                          fg_color="transparent", hover_color=COLORS["bg_input"],
                          text_color=COLORS["accent"],
                          font=("Helvetica", 13, "bold"),
                          command=self._build_cadastro).pack(pady=(4, 24))

        def _build_cadastro(self):
            self._limpar()
            f = self.frm
            self.foto_b64 = None

            label_titulo(f, "Criar conta", size=20,
                         color=COLORS["text_primary"]).pack(pady=(28, 16))

            # Foto de perfil
            foto_frame = ctk.CTkFrame(f, fg_color="transparent")
            foto_frame.pack(pady=(0, 16))
            self.foto_label = ctk.CTkLabel(foto_frame, text="👤",
                                           font=("Helvetica", 48),
                                           fg_color=COLORS["bg_input"],
                                           corner_radius=50,
                                           width=90, height=90)
            self.foto_label.pack()

            def escolher_foto():
                b64 = escolher_imagem()
                if b64:
                    self.foto_b64 = b64
                    img = b64_para_ctk(b64, size=(90, 90), circular=True)
                    if img:
                        self.foto_label.configure(image=img, text="")
                        self.foto_preview = img

            ctk.CTkButton(foto_frame, text="📷 Adicionar foto",
                          fg_color="transparent",
                          text_color=COLORS["accent"],
                          hover_color=COLORS["bg_input"],
                          font=("Helvetica", 11),
                          command=escolher_foto).pack(pady=4)

            self.c_nome  = campo(f, "Nome completo")
            self.c_nome.pack(pady=5, padx=30)
            self.c_email = campo(f, "E-mail")
            self.c_email.pack(pady=5, padx=30)
            self.c_tel   = campo(f, "Telefone (+244 9XX XXX XXX)")
            self.c_tel.pack(pady=5, padx=30)
            self.c_senha = campo(f, "Senha", show="•")
            self.c_senha.pack(pady=5, padx=30)

            label_sub(f, "Bio (opcional):").pack(anchor="w", padx=30)
            self.c_bio = ctk.CTkTextbox(f, width=300, height=60,
                                        fg_color=COLORS["bg_input"],
                                        text_color=COLORS["text_primary"],
                                        font=("Helvetica", 12))
            self.c_bio.pack(pady=5, padx=30)

            label_sub(f, "Tipo de conta:").pack(pady=(10, 4))
            self.tipo_var = StringVar(value="cliente")
            row = ctk.CTkFrame(f, fg_color="transparent")
            row.pack()
            ctk.CTkRadioButton(row, text="Cliente", variable=self.tipo_var,
                               value="cliente",
                               text_color=COLORS["text_primary"],
                               fg_color=COLORS["accent"]).pack(side="left", padx=12)
            ctk.CTkRadioButton(row, text="Prestador", variable=self.tipo_var,
                               value="prestador",
                               text_color=COLORS["text_primary"],
                               fg_color=COLORS["accent"]).pack(side="left", padx=12)

            botao(f, "CRIAR CONTA →", self._fazer_cadastro,
                  color=COLORS["accent3"], fg="white").pack(pady=(20, 8), padx=30)
            ctk.CTkButton(f, text="← Já tenho conta",
                          fg_color="transparent", hover_color=COLORS["bg_input"],
                          text_color=COLORS["accent"],
                          font=("Helvetica", 12),
                          command=self._build_login).pack(pady=(0, 24))

        def _fazer_login(self):
            ok, res = login_usuario(self.e_email.get(), self.e_senha.get())
            if ok:
                self.on_login(res)
            else:
                messagebox.showerror("Erro", res)

        def _fazer_cadastro(self):
            bio = self.c_bio.get("1.0", "end").strip()
            ok, msg = registrar_usuario(
                self.c_nome.get(), self.c_email.get(),
                self.c_tel.get(), self.tipo_var.get(),
                self.c_senha.get(), self.foto_b64, bio
            )
            if ok:
                messagebox.showinfo("✅ Sucesso", msg)
                self._build_login()
            else:
                messagebox.showerror("Erro", msg)

    # ── DASHBOARD ────────────────────────────
    class Dashboard(ctk.CTkFrame):
        def __init__(self, master, usuario, on_logout):
            super().__init__(master, fg_color=COLORS["bg_dark"])
            self.usuario   = usuario
            self.on_logout = on_logout
            self._build()

        def _build(self):
            self._build_sidebar()
            self._build_content()
            self.mostrar_home()

        def _build_sidebar(self):
            sb = ctk.CTkFrame(self, width=230, fg_color=COLORS["bg_card"],
                              corner_radius=0)
            sb.pack(side="left", fill="y")
            sb.pack_propagate(False)

            # Avatar
            avatar_frame = ctk.CTkFrame(sb, fg_color="transparent")
            avatar_frame.pack(pady=(30, 8))

            foto = self.usuario.get("foto_perfil")
            if foto:
                img = b64_para_ctk(foto, size=(72, 72), circular=True)
                if img:
                    ctk.CTkLabel(avatar_frame, image=img, text="").pack()
                else:
                    ctk.CTkLabel(avatar_frame, text="👤",
                                 font=("Helvetica", 36)).pack()
            else:
                ctk.CTkLabel(avatar_frame, text="👤",
                             font=("Helvetica", 36),
                             fg_color=COLORS["bg_input"],
                             corner_radius=36, width=72, height=72).pack()

            nome_curto = self.usuario['nome'].split()[0]
            ctk.CTkLabel(sb, text=nome_curto,
                         font=("Georgia", 15, "bold"),
                         text_color=COLORS["text_primary"]).pack(pady=(6, 2))

            badge = COLORS["accent"] if self.usuario["tipo"] == "prestador" else COLORS["accent3"]
            ctk.CTkLabel(sb, text=self.usuario["tipo"].upper(),
                         font=("Helvetica", 10, "bold"),
                         text_color=badge).pack(pady=(0, 16))

            separador(sb).pack(fill="x", padx=16, pady=8)

            menus = [
                ("🏠  Início",          self.mostrar_home),
                ("🔍  Buscar Serviços", self.mostrar_busca),
            ]
            if self.usuario["tipo"] == "prestador":
                menus.append(("➕  Publicar Serviço", self.mostrar_publicar))
                menus.append(("📋  Meus Serviços",    self.mostrar_meus))

            for texto, cmd in menus:
                ctk.CTkButton(sb, text=texto, command=cmd,
                              fg_color="transparent",
                              hover_color=COLORS["bg_input"],
                              text_color=COLORS["text_primary"],
                              anchor="w", font=("Helvetica", 13),
                              width=210, height=40,
                              corner_radius=8).pack(pady=2, padx=10)

            separador(sb).pack(fill="x", padx=16, pady=8)

            # Online badge
            online_frame = ctk.CTkFrame(sb, fg_color=COLORS["bg_input"], corner_radius=8)
            online_frame.pack(fill="x", padx=14, pady=4)
            ctk.CTkLabel(online_frame, text="🌐 Versão Web",
                         font=("Helvetica", 11, "bold"),
                         text_color=COLORS["accent4"]).pack(pady=4)
            ctk.CTkLabel(online_frame, text="localhost:5000",
                         font=("Helvetica", 10),
                         text_color=COLORS["text_secondary"]).pack(pady=(0, 6))

            ctk.CTkButton(sb, text="🚪  Sair", command=self.on_logout,
                          fg_color="transparent", hover_color="#7F1D1D",
                          text_color=COLORS["accent2"],
                          anchor="w", font=("Helvetica", 13),
                          width=210, height=40,
                          corner_radius=8).pack(side="bottom", pady=20, padx=10)

        def _build_content(self):
            self.content = ctk.CTkScrollableFrame(self,
                                                   fg_color=COLORS["bg_dark"],
                                                   scrollbar_button_color=COLORS["border"])
            self.content.pack(side="left", fill="both", expand=True)

        def _limpar_content(self):
            for w in self.content.winfo_children():
                w.destroy()

        # ── HOME ─────────────────────────────
        def mostrar_home(self):
            self._limpar_content()
            f = self.content

            # Header
            header = ctk.CTkFrame(f, fg_color=COLORS["bg_card"], corner_radius=16)
            header.pack(fill="x", padx=24, pady=(24, 12))

            inner = ctk.CTkFrame(header, fg_color="transparent")
            inner.pack(fill="x", padx=24, pady=20)

            nome_curto = self.usuario['nome'].split()[0]
            label_titulo(inner, f"Olá, {nome_curto}! 👋", size=24).pack(anchor="w")
            label_sub(inner, f"Cabinda Services · {datetime.now().strftime('%d/%m/%Y')}",
                      size=12).pack(anchor="w", pady=4)

            # Stats
            st = estatisticas()
            stats_row = ctk.CTkFrame(inner, fg_color="transparent")
            stats_row.pack(anchor="w", pady=(12, 0))

            for titulo, valor, cor in [
                ("Clientes",    st["clientes"],    COLORS["accent3"]),
                ("Prestadores", st["prestadores"], COLORS["accent"]),
                ("Serviços",    st["servicos"],    COLORS["accent4"]),
            ]:
                stat = ctk.CTkFrame(stats_row, fg_color=COLORS["bg_input"],
                                    corner_radius=10, width=120)
                stat.pack(side="left", padx=6)
                ctk.CTkLabel(stat, text=str(valor),
                             font=("Georgia", 28, "bold"),
                             text_color=cor).pack(pady=(10, 0))
                ctk.CTkLabel(stat, text=titulo,
                             font=("Helvetica", 11),
                             text_color=COLORS["text_secondary"]).pack(pady=(0, 10))

            # Destaques
            label_titulo(f, "✨ Serviços em Destaque", size=16,
                         color=COLORS["text_primary"]).pack(anchor="w", padx=28, pady=(20, 8))

            servicos = listar_servicos()[:4]
            if not servicos:
                label_sub(f, "Nenhum serviço cadastrado ainda.").pack(pady=20)
            for s in servicos:
                self._card_servico(f, s)

        # ── BUSCA ─────────────────────────────
        def mostrar_busca(self):
            self._limpar_content()
            f = self.content

            label_titulo(f, "🔍 Buscar Serviços").pack(anchor="w", padx=28, pady=(24, 10))

            barra = ctk.CTkFrame(f, fg_color="transparent")
            barra.pack(fill="x", padx=28, pady=4)
            self.busca_entry = campo(barra, "Ex: eletricista, cozinheira...", width=420)
            self.busca_entry.pack(side="left", padx=(0, 10))
            botao(barra, "Buscar", self._executar_busca, width=120, height=40).pack(side="left")

            self.resultado_frame = ctk.CTkFrame(f, fg_color="transparent")
            self.resultado_frame.pack(fill="both", expand=True)
            self._executar_busca()

        def _executar_busca(self):
            termo = self.busca_entry.get() if hasattr(self, "busca_entry") else ""
            for w in self.resultado_frame.winfo_children():
                w.destroy()
            resultados = listar_servicos(termo)
            if not resultados:
                label_sub(self.resultado_frame,
                          "Nenhum serviço encontrado.").pack(pady=30)
                return
            for s in resultados:
                self._card_servico(self.resultado_frame, s)

        # ── CARD DE SERVIÇO ───────────────────
        def _card_servico(self, parent, s):
            sid, nome, titulo, descricao, categoria, preco, media, total_av, foto_perfil, foto1 = s

            c = card(parent)
            c.pack(fill="x", padx=24, pady=6)

            # Foto do serviço (banner)
            if foto1:
                img = b64_para_ctk(foto1, size=(600, 160))
                if img:
                    banner = ctk.CTkLabel(c, image=img, text="",
                                          corner_radius=10)
                    banner.pack(fill="x", padx=12, pady=(12, 0))
                    banner._img_ref = img

            # Info do prestador
            top = ctk.CTkFrame(c, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 4))

            # Avatar do prestador
            if foto_perfil:
                av = b64_para_ctk(foto_perfil, size=(36, 36), circular=True)
                if av:
                    lbl = ctk.CTkLabel(top, image=av, text="")
                    lbl.pack(side="left", padx=(0, 8))
                    lbl._img_ref = av
            else:
                ctk.CTkLabel(top, text="👤",
                             font=("Helvetica", 18),
                             fg_color=COLORS["bg_input"],
                             corner_radius=18, width=36, height=36).pack(side="left", padx=(0, 8))

            info_col = ctk.CTkFrame(top, fg_color="transparent")
            info_col.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(info_col, text=titulo,
                         font=("Georgia", 15, "bold"),
                         text_color=COLORS["text_primary"]).pack(anchor="w")
            ctk.CTkLabel(info_col, text=f"👤 {nome}  ·  🏷️ {categoria}",
                         font=("Helvetica", 11),
                         text_color=COLORS["text_secondary"]).pack(anchor="w")

            # Preço e estrelas
            right_col = ctk.CTkFrame(top, fg_color="transparent")
            right_col.pack(side="right")
            ctk.CTkLabel(right_col, text=f"Kz {preco}",
                         font=("Georgia", 15, "bold"),
                         text_color=COLORS["accent"]).pack(anchor="e")
            ctk.CTkLabel(right_col, text=f"{estrelas(media)} ({total_av})",
                         font=("Helvetica", 11),
                         text_color=COLORS["accent"]).pack(anchor="e")

            # Descrição
            if descricao:
                ctk.CTkLabel(c, text=descricao[:140] + ("..." if len(descricao) > 140 else ""),
                             font=("Helvetica", 12),
                             text_color=COLORS["text_secondary"],
                             wraplength=560, justify="left").pack(anchor="w", padx=14, pady=6)

            # Botão avaliar
            bot = ctk.CTkFrame(c, fg_color="transparent")
            bot.pack(fill="x", padx=14, pady=(4, 12))
            botao(bot, "⭐ Avaliar Serviço",
                  lambda s=sid: self._abrir_avaliacao(s),
                  color=COLORS["bg_input"], fg=COLORS["accent"],
                  width=160, height=36).pack(side="right")

        def _abrir_avaliacao(self, servico_id):
            import customtkinter as ctk2
            from tkinter import StringVar as SV

            win = ctk2.CTkToplevel(self)
            win.title("Avaliar Serviço")
            win.geometry("380x320")
            win.configure(fg_color=COLORS["bg_dark"])
            win.grab_set()

            label_titulo(win, "⭐ Avaliar Serviço", size=18).pack(pady=(24, 4))
            label_sub(win, "Sua nota (1 a 5):").pack()

            nota_var = SV(value="5")
            ctk2.CTkSlider(win, from_=1, to=5, number_of_steps=4,
                           variable=nota_var,
                           button_color=COLORS["accent"],
                           progress_color=COLORS["accent"]).pack(pady=10, padx=40, fill="x")

            coment = campo(win, "Comentário (opcional)", width=320)
            coment.pack(pady=10)

            def enviar():
                ok, msg = avaliar_servico(servico_id, self.usuario["id"],
                                          int(float(nota_var.get())), coment.get())
                messagebox.showinfo("✅ Info", msg)
                win.destroy()

            botao(win, "ENVIAR AVALIAÇÃO", enviar, width=220).pack(pady=16)

        # ── PUBLICAR ──────────────────────────
        def mostrar_publicar(self):
            self._limpar_content()
            f = self.content
            self._fotos_b64 = [None, None, None]

            label_titulo(f, "➕ Publicar Serviço").pack(anchor="w", padx=28, pady=(24, 4))
            label_sub(f, "Alcance clientes em Cabinda").pack(anchor="w", padx=28, pady=(0, 16))

            frm = card(f)
            frm.pack(padx=28, fill="x", pady=4)

            self.p_titulo = campo(frm, "Título (ex: Canalizador profissional)")
            self.p_titulo.pack(pady=8, padx=24)

            cats = ["Construção", "Elétrica", "Canalização", "Limpeza",
                    "Cozinha", "Transporte", "Beleza", "Tecnologia", "Outro"]
            label_sub(frm, "Categoria:").pack(anchor="w", padx=24)
            self.p_cat = ctk.CTkOptionMenu(frm, values=cats, width=300,
                                           fg_color=COLORS["bg_input"],
                                           button_color=COLORS["accent"],
                                           text_color=COLORS["text_primary"])
            self.p_cat.pack(pady=6, padx=24)

            self.p_preco = campo(frm, "Preço em Kz ou 'A combinar'")
            self.p_preco.pack(pady=8, padx=24)

            label_sub(frm, "Descrição:").pack(anchor="w", padx=24)
            self.p_desc = ctk.CTkTextbox(frm, width=300, height=90,
                                         fg_color=COLORS["bg_input"],
                                         text_color=COLORS["text_primary"],
                                         font=("Helvetica", 12))
            self.p_desc.pack(pady=6, padx=24)

            # Upload de fotos
            label_sub(frm, "📸 Fotos do serviço (até 3):").pack(anchor="w", padx=24, pady=(10, 4))
            fotos_row = ctk.CTkFrame(frm, fg_color="transparent")
            fotos_row.pack(padx=24, anchor="w")
            self._foto_labels = []

            for i in range(3):
                col = ctk.CTkFrame(fotos_row, fg_color="transparent")
                col.pack(side="left", padx=6)

                lbl = ctk.CTkLabel(col, text=f"📷 Foto {i+1}",
                                   width=88, height=88,
                                   fg_color=COLORS["bg_input"],
                                   corner_radius=8,
                                   text_color=COLORS["text_secondary"],
                                   font=("Helvetica", 11))
                lbl.pack()
                self._foto_labels.append(lbl)

                def adicionar(idx=i, lbl=lbl):
                    b64 = escolher_imagem()
                    if b64:
                        self._fotos_b64[idx] = b64
                        img = b64_para_ctk(b64, size=(88, 88))
                        if img:
                            lbl.configure(image=img, text="")
                            lbl._img_ref = img

                ctk.CTkButton(col, text="+ Adicionar",
                              fg_color="transparent",
                              text_color=COLORS["accent"],
                              hover_color=COLORS["bg_input"],
                              font=("Helvetica", 10),
                              width=88, height=24,
                              command=adicionar).pack(pady=4)

            botao(frm, "PUBLICAR SERVIÇO", self._publicar,
                  color=COLORS["accent3"], fg="white").pack(pady=(16, 24), padx=24)

        def _publicar(self):
            ok, msg = adicionar_servico(
                self.usuario["id"],
                self.p_titulo.get(),
                self.p_desc.get("1.0", "end").strip(),
                self.p_cat.get(),
                self.p_preco.get(),
                self._fotos_b64[0],
                self._fotos_b64[1],
                self._fotos_b64[2],
            )
            messagebox.showinfo("✅ Info", msg)
            if ok:
                self.mostrar_meus()

        # ── MEUS SERVIÇOS ─────────────────────
        def mostrar_meus(self):
            self._limpar_content()
            f = self.content

            label_titulo(f, "📋 Meus Serviços").pack(anchor="w", padx=28, pady=(24, 8))

            servicos = meus_servicos(self.usuario["id"])
            if not servicos:
                label_sub(f, "Você ainda não publicou serviços.").pack(pady=20)
                botao(f, "Publicar primeiro serviço",
                      self.mostrar_publicar, width=240).pack()
                return

            for sid, titulo, cat, preco, foto1 in servicos:
                c = card(f)
                c.pack(fill="x", padx=24, pady=6)

                # Mini banner
                if foto1:
                    img = b64_para_ctk(foto1, size=(560, 100))
                    if img:
                        lbl = ctk.CTkLabel(c, image=img, text="", corner_radius=8)
                        lbl.pack(fill="x", padx=12, pady=(10, 0))
                        lbl._img_ref = img

                row = ctk.CTkFrame(c, fg_color="transparent")
                row.pack(fill="x", padx=14, pady=10)

                ctk.CTkLabel(row, text=titulo,
                             font=("Georgia", 14, "bold"),
                             text_color=COLORS["text_primary"]).pack(side="left")
                ctk.CTkLabel(row, text=f"Kz {preco}",
                             font=("Helvetica", 13, "bold"),
                             text_color=COLORS["accent"]).pack(side="right")

                ctk.CTkLabel(c, text=f"🏷️ {cat}",
                             font=("Helvetica", 11),
                             text_color=COLORS["text_secondary"]).pack(anchor="w", padx=14)

                def apagar(s=sid):
                    if messagebox.askyesno("Confirmar", "Apagar este serviço?"):
                        deletar_servico(s)
                        self.mostrar_meus()

                botao(c, "🗑️ Apagar", apagar,
                      color=COLORS["accent2"], fg="white",
                      width=100, height=34).pack(anchor="e", padx=14, pady=10)

    # ── APP PRINCIPAL ────────────────────────
    class App(ctk.CTk):
        def __init__(self):
            super().__init__()
            self.title("Cabinda Services 🇦🇴")
            self.geometry("1100x700")
            self.minsize(900, 600)
            self.configure(fg_color=COLORS["bg_dark"])
            iniciar_banco()
            self._tela = None
            self.mostrar_auth()

        def _limpar(self):
            if self._tela:
                self._tela.destroy()

        def mostrar_auth(self):
            self._limpar()
            self._tela = TelaAuth(self, on_login=self.mostrar_dashboard)
            self._tela.pack(fill="both", expand=True)

        def mostrar_dashboard(self, usuario):
            self._limpar()
            self._tela = Dashboard(self, usuario, on_logout=self.mostrar_auth)
            self._tela.pack(fill="both", expand=True)

    app = App()
    app.mainloop()


# ══════════════════════════════════════════════
#  ENTRY POINT
# ══════════════════════════════════════════════
if __name__ == "__main__":
    iniciar_banco()
    modo = sys.argv[1] if len(sys.argv) > 1 else "--desktop"

    if modo == "--web":
        iniciar_flask()
    elif modo == "--both":
        t = threading.Thread(target=iniciar_flask, daemon=True)
        t.start()
        iniciar_desktop()
    else:
        iniciar_desktop()

