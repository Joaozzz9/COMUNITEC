\
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import os, json, datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "chave-secreta-comunitecz-v2"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

PRODUTOS = [
    {"id": 1, "nome": "Pi Lite Linux Box", "descricao": "Kit básico com Linux Mint", "preco": 350.00, "imagem": "images/pc1.svg"},
    {"id": 2, "nome": "Pi Starter Duo", "descricao": "Sistema Ubuntu Mate pronto", "preco": 599.00, "imagem": "images/pc2.svg"},
    {"id": 3, "nome": "Pi Dev Pro", "descricao": "Kit GPIO + DietPi", "preco": 899.00, "imagem": "images/pc3.svg"},
    {"id": 4, "nome": "Pi Maker Station", "descricao": "Estação maker com Debian", "preco": 1299.00, "imagem": "images/pc4.svg"},
    {"id": 5, "nome": "Pi Home Server", "descricao": "Servidor doméstico com RetroPie", "preco": 1799.00, "imagem": "images/pc5.svg"},
    {"id": 6, "nome": "Pi Vision Kit", "descricao": "Kit de visão computacional", "preco": 2099.00, "imagem": "images/pc6.svg"},
    {"id": 7, "nome": "Pi Ultimate DevBox", "descricao": "Workstation para desenvolvimento", "preco": 2599.00, "imagem": "images/pc7.svg"},
    {"id": 8, "nome": "Pi Titan Elite", "descricao": "Máquina top com Linux Fedora", "preco": 2999.00, "imagem": "images/pc8.svg"},
]

ACESSORIOS = {
    "Gamer": 257.99,
    "Escritório": 162.99
}

PEDIDOS_FILE = os.path.join(BASE_DIR, "pedidos.json")

def save_pedido(pedido):
    pedidos = []
    if os.path.exists(PEDIDOS_FILE):
        try:
            with open(PEDIDOS_FILE, "r", encoding="utf-8") as f:
                pedidos = json.load(f)
        except Exception:
            pedidos = []
    pedidos.append(pedido)
    with open(PEDIDOS_FILE, "w", encoding="utf-8") as f:
        json.dump(pedidos, f, ensure_ascii=False, indent=2)

def get_produto(pid):
    return next((p for p in PRODUTOS if p["id"] == pid), None)

@app.template_filter("moeda")
def moeda(v):
    try:
        return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:
        return f"R$ {v}"

@app.route("/")
def index():
    return render_template("index.html", produtos=PRODUTOS)

@app.route("/perfil", methods=["GET", "POST"])
def perfil():
    if request.method == "POST":
        nome = request.form.get("nome","").strip()
        endereco = request.form.get("endereco","").strip()
        foto = request.files.get("foto")
        foto_rel = session.get("usuario", {}).get("foto")
        if foto and foto.filename:
            filename = secure_filename(foto.filename)
            foto.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            foto_rel = f"uploads/{filename}"
        session["usuario"] = {"nome": nome, "endereco": endereco, "foto": foto_rel}
        flash("Perfil salvo com sucesso!", "success")
        return redirect(url_for("perfil"))
    return render_template("perfil.html", usuario=session.get("usuario"))

@app.route("/patrocinar")
def patrocinar():
    return render_template("patrocinar.html")

# Cart helpers
def _cart():
    return session.get("cart", {})

def _save_cart(cart):
    session["cart"] = cart

@app.route("/comprar/<int:produto_id>", methods=["GET","POST"])
def comprar(produto_id):
    produto = get_produto(produto_id)
    if not produto:
        flash("Produto não encontrado.", "danger")
        return redirect(url_for("index"))
    if request.method == "POST":
        quantidade = int(request.form.get("quantidade", "1"))
        mouse = request.form.get("mouse") == "sim"
        mouse_tipo = request.form.get("mouse_tipo") if mouse else None
        teclado = request.form.get("teclado") == "sim"
        teclado_tipo = request.form.get("teclado_tipo") if teclado else None
        fone = request.form.get("fone") == "sim"
        fone_tipo = request.form.get("fone_tipo") if fone else None

        cart = _cart()
        pid = str(produto_id)
        # store latest selection - allow multiple qty
        cart[pid] = {
            "produto_id": produto_id,
            "quantidade": quantidade,
            "mouse": mouse_tipo,
            "teclado": teclado_tipo,
            "fone": fone_tipo
        }
        _save_cart(cart)
        flash(f"{produto['nome']} adicionado ao carrinho.", "success")
        return redirect(url_for("ver_carrinho"))
    return render_template("compra.html", produto=produto, acessorios=ACESSORIOS)

@app.route("/carrinho")
def ver_carrinho():
    cart = _cart()
    itens = []
    total = 0.0
    for pid, data in cart.items():
        p = get_produto(int(pid))
        if not p:
            continue
        qty = data.get("quantidade",1)
        subtotal = p["preco"] * qty
        acessorios_list = []
        for key in ("mouse","teclado","fone"):
            tipo = data.get(key)
            if tipo:
                preco = ACESSORIOS.get(tipo, 0.0)
                subtotal += preco
                acessorios_list.append({"tipo": key, "nome": tipo, "preco": preco})
        itens.append({"produto": p, "quantidade": qty, "acessorios": acessorios_list, "subtotal": subtotal})
        total += subtotal
    return render_template("carrinho.html", itens=itens, total=total)

@app.route("/carrinho/alterar/<int:produto_id>", methods=["POST"])
def alterar_quantidade(produto_id):
    acao = request.form.get("acao")
    cart = _cart()
    pid = str(produto_id)
    if pid not in cart:
        flash("Item não está no carrinho.", "warning")
        return redirect(url_for("ver_carrinho"))
    if acao == "mais":
        cart[pid]["quantidade"] = cart[pid].get("quantidade",1) + 1
    elif acao == "menos":
        if cart[pid].get("quantidade",1) <= 1:
            cart.pop(pid, None)
        else:
            cart[pid]["quantidade"] = cart[pid].get("quantidade",1) - 1
    _save_cart(cart)
    return redirect(url_for("ver_carrinho"))

@app.route("/carrinho/remover/<int:produto_id>")
def remover_item(produto_id):
    cart = _cart()
    pid = str(produto_id)
    if pid in cart:
        cart.pop(pid, None)
        _save_cart(cart)
        flash("Item removido.", "info")
    return redirect(url_for("ver_carrinho"))

@app.route("/checkout", methods=["POST"])
def checkout():
    usuario = session.get("usuario", {})
    if not usuario.get("nome") or not usuario.get("endereco"):
        flash("Por favor, preencha seu perfil com nome e endereço antes de finalizar.", "warning")
        return redirect(url_for("perfil"))
    cart = _cart()
    if not cart:
        flash("Carrinho vazio.", "warning")
        return redirect(url_for("index"))
    itens_pedido = []
    total = 0.0
    for pid, data in cart.items():
        p = get_produto(int(pid))
        if not p: continue
        qty = data.get("quantidade",1)
        subtotal = p["preco"] * qty
        acess = []
        for key in ("mouse","teclado","fone"):
            tipo = data.get(key)
            if tipo:
                preco = ACESSORIOS.get(tipo,0.0)
                acess.append({"item": key, "tipo": tipo, "preco": preco})
                subtotal += preco
        itens_pedido.append({"produto_id": p["id"], "nome": p["nome"], "quantidade": qty, "acessorios": acess, "subtotal": subtotal})
        total += subtotal
    pedido = {
        "cliente": usuario.get("nome"),
        "endereco": usuario.get("endereco"),
        "itens": itens_pedido,
        "total": total,
        "data": datetime.datetime.now().isoformat()
    }
    save_pedido(pedido)
    session.pop("cart", None)
    return render_template("confirmacao.html", pedido=pedido, email_contact="comunitecz@gmail.com")

@app.route("/pedidos.json")
def listar_pedidos():
    if os.path.exists(PEDIDOS_FILE):
        with open(PEDIDOS_FILE, "r", encoding="utf-8") as f:
            return jsonify(json.load(f))
    return jsonify([])

if __name__ == "__main__":
    app.run(debug=True)
