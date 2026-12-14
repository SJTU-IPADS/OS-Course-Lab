"""Figures of part 1: the KV cache stored contiguously.

The first figure uses a short sequence. The capacity example follows the
same Qwen3-32B request from admission until the end of generation.

The functions stand in the order of their pages.
"""

from pakit import *

A, B, C = REQ[0], REQ[1], REQ[2]
WORDS = ["Four", "score", "and", "seven", "years", "ago", "our", "fathers", "brought", "forth"]


def kv_column(x, y, cw, word, style, size=15):
    """The k over v of one token, the word above."""
    out = [label(x + cw / 2, y - 14, word, size, INK, "bold" if style == NEW else "normal")]
    out += slot(x, y, cw, 30, "k", style, size=16)
    out += slot(x, y + 30, cw, 30, "v", style, size=16)
    return out


def kv_cache():
    """Fan the same input out to the lookup and the cache write."""
    out = [label(25, 14, "一层中的一次 decode", 17, INK, "bold", "start")]
    x, y, cw = 132, 73, 74
    out += [label(112, y+17, "KV cache", 17, INK, "bold", "end"),
            label(112, y+43, "8 个位置", 15, MUTED, anchor="end")]
    for i in range(8):
        out += kv_column(x + i*cw, y, cw, WORDS[i], NEW if i == 7 else A, 16)
    out += brace(x, x+7*cw, 46, BLUE, "直接复用", below=False)
    out += slot(26, 179, 110, 44, "fathers", NEW, size=18, weight="bold")
    out += [arrow(140, 201, 196, 201), arrow(728, 103, 791, 103)]
    out += node(200, 179, 150, 44, "计算 q、k、v", MODEL, size=17)
    out += [elbow([(300, 176), (300, 157), (687, 157), (687, 137)], ORANGE, FLOW_W),
            label(495, 177, "追加新的键和值", 16, INK),
            elbow([(354, 201), (850, 201), (850, 135)], ORANGE, FLOW_W),
            label(748, 184, "查询 q", 16, INK)]
    out += node(795, 75, 110, 56, "注意力", MODEL, size=18)
    out += [arrow(909, 103, 943, 103), label(968, 103, "输出", 17, INK, "bold")]
    put("kv-cache", 1000, 234, out)


def kv_token():
    """Separate per-token state from the proportional growth of a request."""
    out = [label(176, 19, "一个 token 的键和值", 18, INK, "bold"),
           label(682, 19, "同一个请求在两个时刻的 KV cache", 18, INK, "bold"),
           guide(356, 5, 356, 233)]
    for i, title in enumerate(("第 1 层", "第 2 层", "⋮", "第 64 层")):
        y = 47 + 37*i
        if i == 2:
            out.append(label(193, y+15, "⋮", 20, MUTED))
            continue
        out.append(label(95, y+15, title, 16, MUTED, anchor="end"))
        out += slot_row(108, y, ["k", "v"], 86, 30, A, size=17)
    out += brace(108, 280, 196, BLUE, "256 KiB", size=19)
    for i, (n, amount) in enumerate(((8192, 2), (32768, 8))):
        y = 70 + 92*i
        out.append(label(397, y-16, f"{n} 个 token", 16, INK, anchor="start"))
        out += [rect(397, y, amount*62, 42, *A, rx=2),
                label(397+amount*62+13, y+21, f"{amount} GiB", 20, BLUE, "bold", "start")]
    out.append(guide(521, 115, 521, 159))
    put("kv-token", 1000, 241, out)


def request_space(x, width, name, owner):
    """Each 8 GiB reservation starts with 2 GiB of written keys and values."""
    used = width / 4
    out = brace(x+3, x+width-3, 43, owner[1], f"请求 {name} · 预留 8 GiB", 18, below=False)
    out += slot(x, 53, used, 55, "已写入 2 GiB", owner, size=17, weight="bold")
    out += slot(x+used, 53, width-used, 55, "尚未写入 6 GiB", reserved(owner),
                size=17, color=owner[1], dash=HELD)
    return out


def kv_region():
    out = request_space(50, 960, "A", A)
    out += [arrow(291, 153, 291, 111, ORANGE, ACT_W),
            label(309, 134, "向后追加", 16, INK, anchor="start")]
    out += node(200, 157, 182, 38, "新 token 的键和值", NEW, size=16)
    put("kv-region", 1060, 208, out)


def gpu_memory():
    """A and B have reserved the entire 16 GiB. The 2 GiB input of C cannot use A's space."""
    out = request_space(50, 480, "A", A) + request_space(530, 480, "B", B)
    out += slot(290, 173, 120, 55, "2 GiB", C, size=17, weight="bold")
    out += [owner_label(272, 200, "请求 C 的输入", C, "end"),
            arrow(350, 169, 350, 113, PURPLE, ACT_W),
            label(378, 141, "已留给 A", 16, RED, "bold", "start")]
    out += cross(350, 140, 12)
    put("gpu-memory", 1060, 240, out)


def internal_fragmentation():
    """The 6 GiB available to A initially splits into 1 GiB written and 5 GiB unused."""
    x, unit, h = 151, 109, 56
    out = brace(x+3, x+8*unit-3, 44, BLUE, "请求 A · 预留 8 GiB", 18, below=False)
    for y, caption in [(55, "C 到达时"), (156, "A 结束前")]:
        out.append(label(x-21, y+h/2, caption, 18, INK, "bold", "end"))
        out += slot(x, y, 2*unit, h, "输入 2 GiB", A, size=18, weight="bold")
    out += slot(x+2*unit, 55, 6*unit, h, "尚未写入 6 GiB", reserved(A),
                size=18, color=BLUE, dash=HELD)
    out += [guide(x+2*unit, 114, x+2*unit, 153), guide(x+8*unit, 114, x+8*unit, 153)]
    out += slot(x+2*unit, 156, unit, h, "新增 1 GiB", NEW, size=16, weight="bold")
    out += slot(x+3*unit, 156, 5*unit, h, "始终未用 5 GiB", INTERNAL,
                size=18, color=RED, weight="bold")
    put("internal-fragmentation", 1060, 230, out)


if __name__ == "__main__":
    kv_cache()
    kv_token()
    kv_region()
    gpu_memory()
    internal_fragmentation()
