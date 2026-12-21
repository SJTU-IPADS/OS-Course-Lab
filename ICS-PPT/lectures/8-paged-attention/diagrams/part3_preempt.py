"""Figures of part 3: preemption when the physical blocks run out.

Block size 4 throughout. Requests are A blue, B green and C purple.
Every figure shows one example: 12 blocks, A holds 5 (all full), B (two
parallel samples of 11 tokens each) 4, C (10 tokens) 3. A needs a block and C is
preempted. swapping: C's blocks 3, 6, 11 go to RAM blocks 0, 1, 2, A takes
block 3, B ends, C comes back into blocks 1, 4, 6. recomputation: C's 10
tokens are its 7 prompt tokens and 3 decode steps. Free blocks are white. Dashed outlines mark blocks just released.
"""

from pakit import *

BS = 4
OWNERS = ["A", "B", "A", "C", "B", "A", "C", "A", "B", "B", "A", "C"]    # block number -> request
STYLE = {"A": REQ[0], "B": REQ[1], "C": REQ[2]}
PARTIAL = {8: 3, 9: 3, 11: 2}        # tokens in the last blocks of B's two samples and of C


# Keep each physical block in the same column from the initial pool through swap-in.
W = 1060
BW, BH, GAP = 76, 42, 6
GPU_Y, RAM_Y = 66, 166
REQUESTS = [(STYLE[o], f"请求 {o}") for o in "ABC"]


def block_x(k):
    return 70 + k * (BW + GAP)


def row_labels(name, y, above):
    numbers_y = y - 16 if above else y + BH + 16
    out = [label(33, y + BH / 2, name, 19, INK, "bold")]
    for k in range(len(OWNERS)):
        out.append(label(block_x(k) + BW / 2, numbers_y, f"块 {k}", 16, MUTED))
    return out


def row_legend(*items):
    entries = REQUESTS + list(items)
    return legend((W - legend_width(entries, 16)) / 2, 15, entries, 16)


# --- out of blocks -------------------------------------------------------------

def out_of_blocks():
    """One row of twelve blocks. Empty slots still belong to their blocks' owners."""
    # This slide has two list items above the figure, versus three in the animation.
    y = GPU_Y + 7
    out = row_legend((FREE, "块内空位"))
    out += row_labels("显存", y, above=True)
    for k, owner in enumerate(OWNERS):
        x = block_x(k)
        style = STYLE[owner]
        for i in range(BS):
            fill = style if i < PARTIAL.get(k, BS) else FREE
            out += slot(x + i * BW / BS, y, BW / BS, BH, "", fill)
        out.append(block_outline(x, y, BW, BH))
        out.append(owner_label(x + BW / 2, y + BH + 16, owner, style, "middle"))
    out.append(mark_outline(block_x(10) - 3, y - 3, BW + 6, BH + 6))
    empty = sum(BS - n for n in PARTIAL.values())
    out.append(label(W / 2, 177, f"块内空位 {empty} 个      空闲物理块 0 个", 19, INK, "bold"))
    put("out-of-blocks", W, 198, out)


# --- swapping ------------------------------------------------------------------

def memory_row(name, y, state):
    """Each occupied cell names its contents. A leading minus marks a release."""
    out = row_labels(name, y, above=(y == GPU_Y))
    for k in range(len(OWNERS)):
        x = block_x(k)
        value = state.get(k, "")
        if not value:
            out += unit_cell(x, y, BW, BH, "", FREE)
            continue
        released = value.startswith("-")
        contents = value.lstrip("-")
        style = STYLE[contents[0]]
        out += cell(x, y, BW, BH, contents, reserved(style) if released else style,
                    size=18, font=FONT, weight="bold", color=MUTED if released else style[1],
                    width=1.8, dash=HELD if released else None)
    return out


def transfers(gpu_blocks, swapping_out):
    """Route each logical block along its own lane between GPU memory and RAM."""
    out = []
    top, bottom = GPU_Y + BH + 4, RAM_Y - 4
    # The lanes leave the last 20 px before the tip free, so the arrow head has a shaft.
    first = top if swapping_out else top + 20
    step = (bottom - top - 20) / len(gpu_blocks)
    for i, block in enumerate(gpu_blocks):
        src, dest = block_x(block) + BW / 2, block_x(i) + BW / 2
        lane = first + step * (i + 1 if swapping_out else i)
        points = [(src, top), (src, lane), (dest, lane), (dest, bottom)]
        out.append(elbow(points if swapping_out else points[::-1], PURPLE, FLOW_W))
    return out


def swapping():
    """C0, C1 and C2 keep their identities while their physical locations change."""
    old, new = (3, 6, 11), (1, 4, 6)
    held = {i: f"C{i}" for i in range(len(old))}
    gpu = {k: owner for k, owner in enumerate(OWNERS) if owner != "C"}
    released = {**gpu, **{k: "-" + held[i] for i, k in enumerate(old)}}
    after_a = {**gpu, 3: "A"}
    after_b = {k: "-B" if owner == "B" else owner for k, owner in after_a.items()}
    restored = {k: owner for k, owner in after_a.items() if owner != "B"}
    restored.update({k: held[i] for i, k in enumerate(new)})

    def frame(step, device, ram, move=None, mark=None):
        out = row_legend((FREE, "空闲"), (FREE, "刚释放", HELD))
        out += memory_row("显存", GPU_Y, device)
        out += memory_row("RAM", RAM_Y, ram)
        if mark is not None:
            out.append(mark_outline(block_x(mark) - 3, GPU_Y - 3, BW + 6, BH + 6))
        if move:
            out += transfers(old if move == "out" else new, swapping_out=(move == "out"))
        out.append(label(W / 2, 250, step, 18, INK, "bold"))
        return out

    put_frames("swapping", W, 262, [
        frame("1 / 4    通过 PCIe 把 C 的 KV cache 换出到 RAM，释放显存块 3、6、11",
              released, held, move="out"),
        frame("2 / 4    A 取得块 3，显存中还剩两个空闲块", after_a, held, mark=3),
        frame("3 / 4    B 结束，释放显存块 1、4、8、9", after_b, held),
        frame("4 / 4    把 C 的 KV cache 从 RAM 换入显存块 1、4、6",
              restored, {i: "-" + v for i, v in held.items()}, move="in"),
    ])


# --- recomputation ----------------------------------------------------------------------------------

def recomputation():
    """Same ten positions, grouped by dependency, with no assumed elapsed times."""
    out = []
    for j, (title, y) in enumerate([("原来的生成", 55), ("恢复时重算", 180)]):
        out.append(label(143, y+23, title, 18, INK, "bold", "end"))
        for i in range(10):
            x = 166+i*77
            out += slot(x,y,71,46,str(i+1),REQ[2] if i<7 else NEW, size=18)
        if j==0:
            out += brace(166, 699, y-8, PURPLE, "prefill 处理输入", size=17, below=False)
            for i in (7,8,9):
                x = 166+i*77
                out += brace(x, x+71, y-8, INK, "decode", size=15, below=False)
        else:
            out += brace(166, 930, y-8, INK, "10 个 token 都已知，一次 prefill 即可重建", size=17, below=False)
    put("recomputation", 960, 239, out)


def swap_vs_recompute():
    """Two ways to reach the same state with different transmission and compute costs."""
    out = [label(500, 16, "暂停期间保留什么", 17, MUTED, "bold")]
    out += node(16, 98, 148, 64, "暂停 C", REQ[2], size=19)
    out += node(836, 98, 148, 64, "C 继续生成", REQ[2], size=18)
    for y, left, right, name, detail, style in [
        (73, "换出", "换入", "完整的 KV cache", "保存在 RAM 中", META),
        (187, "释放缓存", "重新计算", "已有的 token 序列", "保留生成结果", NEW)
    ]:
        out += node(358, y-33, 284, 66, name, style, size=18, sub=detail)
        out += [elbow([(164,130),(192,130),(192,y),(350,y)],INK,FLOW_W),
                elbow([(650,y),(808,y),(808,130),(832,130)],INK,FLOW_W),
                label(270,y-18,left,17,INK,"bold"), label(730,y-18,right,17,INK,"bold")]
    put("swap-vs-recompute", 1000, 235, out)


if __name__ == "__main__":
    out_of_blocks()
    swapping()
    recomputation()
    swap_vs_recompute()
