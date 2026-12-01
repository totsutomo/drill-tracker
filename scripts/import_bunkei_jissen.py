"""
『文系の数学 実戦力向上編』(河合出版・旧版: 本編90問 + 演習問題110問 = 計200問) を
Drill の DB(本番Turso またはローカル data.db)へ登録する冪等インポートスクリプト。

使い方:
    python scripts/import_bunkei_jissen.py --dry-run   # 件数検証のみ(書き込みなし)
    python scripts/import_bunkei_jissen.py             # .envのTurso(なければdata.db)へ投入
    python scripts/import_bunkei_jissen.py --local     # ローカル data.db へ投入
"""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv

BOOK_META = {
    "title": "文系の数学 実戦力向上編",
    "subject": "数学",
    "slug": "bunkei-math-jissen",
    "sort_order": 5,
}

MAIN_CHAPTERS = [
    (
        1,
        "数と式を中心にして",
        [
            (1, "比例式"),
            (2, "連立不等式"),
            (3, "相反方程式"),
            (4, "余りの問題"),
            (5, "次数を下げる"),
            (6, "解と係数の関係"),
            (7, "共役な虚数解"),
            (8, "高次方程式"),
            (9, "1の虚数立方根 ω"),
            (10, "不等式の証明"),
        ],
    ),
    (
        2,
        "整数を中心にして",
        [
            (11, "不定方程式"),
            (12, "約数の個数"),
            (13, "互いに素に注目する"),
            (14, "ユークリッドの互除法，1次不定方程式"),
            (15, "合同式"),
            (16, "整数のグループ分け"),
            (17, "無理数の証明，背理法"),
            (18, "N!に含まれる因数の個数（何回割れるか）"),
            (19, "分数式の取り扱い"),
        ],
    ),
    (
        3,
        "2次関数，三角関数，指数，対数を中心にして",
        [
            (20, "2次関数の最大最小（2変数関数）"),
            (21, "軸の位置で分ける"),
            (22, "解の配置問題"),
            (23, "不等式の成立条件"),
            (24, "分数式の最大最小（相加相乗平均の大小関係）"),
            (25, "単位円"),
            (26, "三角関数のいろいろな公式"),
            (27, "三角関数の合成(1)"),
            (28, "三角関数の合成(2)"),
            (29, "sinθとcosθの対称式"),
            (30, "倍角戻し"),
            (31, "2直線のなす角"),
            (32, "三角方程式の解の個数"),
            (33, "方程式の実数解とグラフの関係"),
            (34, "指数方程式"),
            (35, "指数の大小比較（指数不等式）"),
            (36, "対数方程式"),
            (37, "対数の大小比較（対数不等式）"),
            (38, "桁数"),
        ],
    ),
    (
        4,
        "図形と式を中心にして",
        [
            (39, "線対称・折れ線の長さ"),
            (40, "円と直線"),
            (41, "原点が中心の円の接線"),
            (42, "2つの円の交点を通る図形"),
            (43, "2つの接点を通る直線，軌跡"),
            (44, "領域と最大最小"),
            (45, "通過領域"),
        ],
    ),
    (
        5,
        "微分法，積分法を中心にして",
        [
            (46, "接線の方程式（2曲線の接する条件）"),
            (47, "3次関数の最大最小"),
            (48, "3次方程式の実数解とグラフ(1)"),
            (49, "3次方程式の実数解とグラフ(2)"),
            (50, "定積分で定められる関数"),
            (51, "絶対値を含む関数の積分"),
            (52, "面積(1)"),
            (53, "面積(2)"),
            (54, "面積(3)"),
            (55, "面積(4)"),
            (56, "面積(5)"),
            (57, "極大値と極小値の差"),
        ],
    ),
    (
        6,
        "三角比，ベクトルを中心にして",
        [
            (58, "三角比の基本公式"),
            (59, "円に内接する四角形"),
            (60, "交点のベクトル"),
            (61, "ベクトルの内積"),
            (62, "内心と外心のベクトル"),
            (63, "外接円の問題"),
            (64, "平面と直線の交点"),
            (65, "平面に下ろした垂線"),
            (66, "平面の方程式"),
            (67, "球面のベクトル方程式"),
        ],
    ),
    (
        7,
        "数列を中心にして",
        [
            (68, "等差数列・等比数列・階差数列"),
            (69, "等比数列（複利計算）"),
            (70, "和に関する条件"),
            (71, "格子点の個数"),
            (72, "群数列"),
            (73, "S-rS法"),
            (74, "2項間漸化式"),
            (75, "3項間漸化式"),
            (76, "数学的帰納法"),
            (77, "必要条件で絞る"),
            (78, "漸化式を\"使う\""),
        ],
    ),
    (
        8,
        "場合の数，確率を中心にして",
        [
            (79, "いろいろな順列"),
            (80, "円順列"),
            (81, "区別できるもののグループ分け"),
            (82, "区別できないもののグループ分け"),
            (83, "すべてを区別して考える"),
            (84, "反復試行の確率"),
            (85, "余事象の確率"),
            (86, "2つの事象の取り扱い"),
            (87, "条件つき確率"),
            (88, "確率の最大値"),
            (89, "確率漸化式(1)"),
            (90, "確率漸化式(2)"),
        ],
    ),
]

PRACTICE_COUNT = 110


def build_sections():
    main_section = {
        "name": "本編",
        "sort_order": 0,
        "chapters": [
            {
                "number": ch_num,
                "name": ch_name,
                "range_from": probs[0][0],
                "range_to": probs[-1][0],
                "sort_order": ch_num - 1,
                "problems": probs,
            }
            for ch_num, ch_name, probs in MAIN_CHAPTERS
        ],
    }
    practice_section = {
        "name": "演習問題",
        "sort_order": 1,
        "chapters": [
            {
                "number": 1,
                "name": "演習問題",
                "range_from": 1,
                "range_to": PRACTICE_COUNT,
                "sort_order": 0,
                "problems": [(n, None) for n in range(1, PRACTICE_COUNT + 1)],
            }
        ],
    }
    return [main_section, practice_section]


def upsert_book(conn, sections):
    row = conn.execute("SELECT id FROM books WHERE slug = ?", (BOOK_META["slug"],)).fetchone()
    if row:
        book_id = row[0]
        conn.execute(
            "UPDATE books SET title = ?, subject = ?, sort_order = ? WHERE id = ?",
            (BOOK_META["title"], BOOK_META["subject"], BOOK_META["sort_order"], book_id),
        )
    else:
        cur = conn.execute(
            "INSERT INTO books (title, subject, slug, sort_order) VALUES (?, ?, ?, ?)",
            (BOOK_META["title"], BOOK_META["subject"], BOOK_META["slug"], BOOK_META["sort_order"]),
        )
        book_id = cur.lastrowid

    inserted_problems = 0
    updated_problems = 0

    for sec in sections:
        srow = conn.execute(
            "SELECT id FROM sections WHERE book_id = ? AND name = ?",
            (book_id, sec["name"]),
        ).fetchone()
        if srow:
            section_id = srow[0]
            conn.execute(
                "UPDATE sections SET sort_order = ? WHERE id = ?",
                (sec["sort_order"], section_id),
            )
        else:
            cur = conn.execute(
                "INSERT INTO sections (book_id, name, sort_order) VALUES (?, ?, ?)",
                (book_id, sec["name"], sec["sort_order"]),
            )
            section_id = cur.lastrowid

        catalog_order = 0
        for ch in sec["chapters"]:
            crow = conn.execute(
                "SELECT id FROM chapters WHERE section_id = ? AND number = ?",
                (section_id, ch["number"]),
            ).fetchone()
            if crow:
                chapter_id = crow[0]
                conn.execute(
                    "UPDATE chapters SET name = ?, range_from = ?, range_to = ?, sort_order = ? WHERE id = ?",
                    (ch["name"], ch["range_from"], ch["range_to"], ch["sort_order"], chapter_id),
                )
            else:
                cur = conn.execute(
                    "INSERT INTO chapters (section_id, number, name, range_from, range_to, sort_order) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (section_id, ch["number"], ch["name"], ch["range_from"], ch["range_to"], ch["sort_order"]),
                )
                chapter_id = cur.lastrowid

            urow = conn.execute(
                "SELECT id FROM units WHERE chapter_id = ? AND sort_order = 0",
                (chapter_id,),
            ).fetchone()
            if urow:
                unit_id = urow[0]
                conn.execute(
                    "UPDATE units SET name = ?, range_from = ?, range_to = ? WHERE id = ?",
                    (ch["name"], ch["range_from"], ch["range_to"], unit_id),
                )
            else:
                cur = conn.execute(
                    "INSERT INTO units (chapter_id, number, name, range_from, range_to, sort_order) "
                    "VALUES (?, 1, ?, ?, ?, 0)",
                    (chapter_id, ch["name"], ch["range_from"], ch["range_to"]),
                )
                unit_id = cur.lastrowid

            for num, title in ch["problems"]:
                catalog_order += 1
                prow = conn.execute(
                    "SELECT id FROM problems WHERE section_id = ? AND number = ?",
                    (section_id, num),
                ).fetchone()
                if prow:
                    conn.execute(
                        "UPDATE problems SET unit_id = ?, title = ?, catalog_order = ? WHERE id = ?",
                        (unit_id, title, catalog_order, prow[0]),
                    )
                    updated_problems += 1
                else:
                    conn.execute(
                        "INSERT INTO problems (unit_id, section_id, number, title, catalog_order) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (unit_id, section_id, num, title, catalog_order),
                    )
                    inserted_problems += 1

    conn.commit()
    return book_id, inserted_problems, updated_problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="件数検証のみ行いDBには書き込まない")
    parser.add_argument("--local", action="store_true", help="Tursoではなくローカル data.db に書き込む")
    args = parser.parse_args()

    sections = build_sections()
    total_problems = sum(len(ch["problems"]) for s in sections for ch in s["chapters"])
    print(f"書籍: {BOOK_META['title']} (slug={BOOK_META['slug']})")
    for s in sections:
        sec_cnt = sum(len(ch["problems"]) for ch in s["chapters"])
        print(f"  セクション [{s['name']}]: {len(s['chapters'])}章 / {sec_cnt}問")
        for ch in s["chapters"]:
            first_p = ch["problems"][0]
            last_p = ch["problems"][-1]
            print(
                f"    第{ch['number']}章 {ch['name']} ({ch['range_from']}-{ch['range_to']}, {len(ch['problems'])}問)"
                f"  先頭: #{first_p[0]} {first_p[1] or ''} / 末尾: #{last_p[0]} {last_p[1] or ''}"
            )
    print(f"合計: {total_problems}問")

    if args.dry_run:
        print("--dry-run のためDB書き込みはスキップしました。")
        return

    if args.local:
        os.environ.pop("TURSO_DATABASE_URL", None)
        os.environ.pop("TURSO_AUTH_TOKEN", None)
    else:
        load_dotenv(ROOT / ".env")

    from database import TURSO_DATABASE_URL, get_connection, init_db

    target = "Turso(本番)" if TURSO_DATABASE_URL else "ローカル data.db"
    print(f"接続先: {target}")
    init_db()
    conn = get_connection()
    book_id, inserted, updated = upsert_book(conn, sections)
    conn.close()
    print(f"完了: book_id={book_id}, 新規={inserted}問, 更新={updated}問")


if __name__ == "__main__":
    main()
