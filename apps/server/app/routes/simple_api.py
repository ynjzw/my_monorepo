from fastapi import Depends,APIRouter
from sqlalchemy.orm import Session
from sqlalchemy import text,insert
from database import get_db
from schemas import NodeBatchIn,LinkBatchIn,PersonalDataUpdate
from models import PersonalData,Nodes,liveCycle,ImportedData,Link,family,world,Structure,Population,solar
import csv, io,json
from PIL import Image, ImageDraw, ImageOps

app=APIRouter()

@app.get('/cropCircle')
def crop_circle(input_path, output_path, size=None, supersample=4):
    """
    将图片裁剪为圆形，输出透明背景的 PNG。
    :param size: 输出边长（像素），None 则用原图短边
    :param supersample: 超采样倍数，用于抗锯齿
    """
    img = Image.open(input_path).convert("RGBA")
    # 居中裁剪为正方形
    img = ImageOps.fit(img, (img.width, img.height), centering=(0.5, 0.5))
    side = min(img.size)
    img = img.crop(((img.width - side) // 2, (img.height - side) // 2,
                    (img.width + side) // 2, (img.height + side) // 2))

    if size:
        img = img.resize((size, size), Image.LANCZOS)
    s = img.width

    # 超采样蒙版：放大 s*supersample 画圆，再缩小，得到平滑边缘
    mask = Image.new("L", (s * supersample, s * supersample), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, s * supersample, s * supersample), fill=255)
    mask = mask.resize((s, s), Image.LANCZOS)

    out = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    out.save(output_path, "PNG")

@app.get('/sum2whole')
def sum2whole(df):
    df['col'] = df['col'] / df['col'].sum() * 100
    df['col'] = df['col'].clip(lower=1)   # 小于 1 置 1

@app.get('/csv_to_tree')
def csv_to_tree(csv_text):
    reader = csv.reader(io.StringIO(csv_text.strip()))
    rows = list(reader)
    header, data = rows[0], rows[1:]

    parent_map = {}  # 父 -> [子...]
    for row in data:
        parent = row[0].strip()
        # 子节点列可能被拆成多列（因引号内逗号），合并
        children_raw = ','.join(row[1:]).strip()
        children = [c.strip() for c in children_raw.split(',') if c.strip()]
        parent_map.setdefault(parent, []).extend(children)

    all_children = set(c for chs in parent_map.values() for c in chs)
    roots = [p for p in parent_map if p not in all_children]
    root_name = '孩子' if '孩子' in roots else (roots[0] if roots else next(iter(parent_map)))

    def build(name):
        node = {'name': name, 'value': 10}
        chs = parent_map.get(name)
        if chs:
            node['children'] = [build(c) for c in chs]
        return node

    tree = {'name': '我', 'value': 100, 'symbolSize': 10, 'children': []}
    if root_name == '孩子':
        tree['children'] = [build(c) for c in parent_map.get('孩子', [])]
    else:
        tree['children'] = [build(root_name)]
    return tree

# ========== 2. 树 -> 圆圈 ==========
def build_circle_node(node):
    obj = {'$count': node.get('value', 10)}
    for child in node.get('children', []):
        obj[child['name']] = build_circle_node(child)
    return obj

@app.get('/tree_to_circle')
def tree_to_circle(tree):
    result = {}
    for child in tree.get('children', []):
        result[child['name']] = build_circle_node(child)
    return {tree['name']: result}

@app.get('/data')
def get_datas(db:Session=Depends(get_db)):
    data = db.query(ImportedData).all()
    return [item.to_dict() for item in data]

@app.get('/nodes')
def get_nodes(db:Session=Depends(get_db)):
    nodes = db.query(Nodes).all()
    return nodes

@app.get('/liveCycle')
def get_liveCycle(db:Session=Depends(get_db)):
    data = db.query(liveCycle).all()
    return data

@app.get('/population_structure')
def get_population_structure(db:Session=Depends(get_db)):
    data = db.query(Population).all()
    return data

@app.get('/base_nodes')
def get_base_nodes(node_type: str ,db:Session=Depends(get_db)):
    data = db.query(Nodes).filter(Nodes.node_type==node_type).all()
    return data

@app.get('/maslow_needs')
def get_maslow_needs(db:Session=Depends(get_db)):
    data = db.query(Nodes).filter(Nodes.node_type=='马斯洛需求').all()
    return data

@app.get('/personal_data')
def get_personal_data(db:Session=Depends(get_db)):
    data = db.query(PersonalData).first()
    return data

@app.get('/old_structure')
def get_old_structure(db:Session=Depends(get_db)):
    data = db.query(Structure).filter(Structure.type=='old').all()
    return data

@app.get('/new_structure')
def get_new_structure(db:Session=Depends(get_db)):
    data = db.query(Structure).filter(Structure.type=='new').all()
    return data

@app.get('/link')
def get_link(db:Session=Depends(get_db)):
    link = db.query(Link).all()
    return link

@app.get('/solar')
def get_solar(db:Session=Depends(get_db)):
    solar = db.query(solar).all()
    return solar

@app.get('/family')
def get_family(db:Session=Depends(get_db)):
    data = db.query(family).all()
    return data

@app.get('/world')
def get_world(db:Session=Depends(get_db)):
    data = db.query(world).all()
    return data

@app.get('/supply_chain')
def get_supply_chain(db:Session=Depends(get_db)):
    data = db.query(Nodes).filter(Nodes.node_type=='供应链').all()
    return data

@app.get('/sidebar_options')
def get_sidebar_options(db:Session=Depends(get_db)):
    industries = db.execute(text(
        "SELECT DISTINCT name FROM industry WHERE type='门类'"
    )).scalars().all()
    subjects = db.execute(text(
        "SELECT DISTINCT name FROM subjects WHERE name IS NOT NULL AND name <> '' ORDER BY name"
    )).scalars().all()
    return {
        "industries": industries,
        "subjects": subjects,
    }

@app.post('/insert_nodes')
def insert_nodes(payload: NodeBatchIn, db:Session=Depends(get_db)):
    rows = [
        {
            "id": n.id,
            "name": n.name,
            "x": n.x,
            "y": n.y,
            "symbolSize": n.symbolSize,
            "symbol": n.symbol
        }
        for n in payload.nodes
    ]
    
    sql = text("""
        INSERT INTO nodes (id, name, x, y, symbol, symbolSize)
        VALUES (:id, :name, :x, :y, :symbol, :symbolSize)
    """)
    db.execute(sql, rows)
    db.commit()

    return {"inserted": len(rows)}

@app.post('/insert_links')
def insert_links(payload: LinkBatchIn, db:Session=Depends(get_db)):
    rows = [n.model_dump() for n in payload.links]    
    stmt = insert(Link).values(rows)
    db.execute(stmt)
    db.commit()

    return {"inserted": len(rows)}


@app.post('/update_personal_data')
def update_personal_data(payload:PersonalDataUpdate,db:Session=Depends(get_db)):
    db.query(PersonalData).filter(PersonalData.user_id == payload.user_id).update({
        "skill": payload.skill,
        "resource": payload.resource,
        "wish": payload.wish,
    })
    db.commit()
