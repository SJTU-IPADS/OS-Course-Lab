"""Figures of part 2: the KV cache managed by paging.

Block size 4 throughout, as in the paper's figures 5 to 8. Request A is
"Four score and seven years ago our" followed by "fathers brought forth";
request B is "It was the best of times". The paging example maps A to 7, 1, 3 and B to 5, 2.

In the copy-on-write subsection the samples of one request
are all request A, blue; they are told apart by their labels and block
tables. The token written in the current step is NEW. A reference count is a
disc next to its physical block; a block copy is an arrow labelled "复制". The
example is one request with two samples, A1 and A2, of the prompt "Four score
and seven years ago our": A1 goes on with "fathers brought forth", A2 with
"mothers built a". no-sharing, shared-prompt and block-cow draw these two
samples.

The functions stand in the order of their pages.
"""

from pakit import *

A = REQ[0]
B = REQ[1]
BS = 4                                   # tokens per block
WORDS_A = ["Four", "score", "and", "seven", "years", "ago", "our", "fathers", "brought", "forth"]
WORDS_B = ["It", "was", "the", "best", "of", "times"]
PLACE_A = [7, 1, 3]                      # logical block -> physical block
PROMPT = ["Four", "score", "and", "seven", "years", "ago", "our"]
SAMPLES = [["fathers", "brought", "forth"], ["mothers", "built", "a"]]


def chunks(words):
    return [words[k:k + BS] for k in range(0, len(words), BS)]


# --- kv-blocks ------------------------------------------------------------------

def kv_blocks():
    """Show the same three groups of tokens in logical and physical order."""
    blocks = chunks(WORDS_A)
    contents = {p: (words, A) for p, words in zip(PLACE_A, blocks)}
    out = [label(249, 17, "按 token 顺序排列的逻辑块", 18, INK, "bold"),
           label(827, 17, "显存中的物理块", 18, INK, "bold")]
    shapes, tops = phys_column(663, 43, 8, BS, 82, 26, contents, gap=5)
    out += shapes
    for i, (phys, words) in enumerate(zip(PLACE_A, blocks)):
        y = 65 + 72*i
        out += block(85, y, words, BS, 82, 42, A, size=16, label=f"块 {i}", label_size=16)
        out.append(arrow(420, y+21, 607, tops[phys]+13, BLUE, MAP_W))
    put("kv-blocks", 1040, 298, out)


# --- block-attention -----------------------------------------------------------

def block_attention():
    """A single query, discontiguous reads and one normalization over all valid slots."""
    out_frames = []
    px, py, cw, ch = 298, 45, 72, 26
    blocks = chunks(WORDS_A)
    contents = {p: (words, A) for p, words in zip(PLACE_A, blocks)}
    for step, active in enumerate(PLACE_A):
        out = [label(130, 17, "同一个查询", 18, INK, "bold"),
               label(px+2*cw, 17, "显存中的物理块", 18, INK, "bold"),
               label(864, 17, "参与注意力计算的 token", 18, INK, "bold")]
        out += node(26, 135, 178, 52, "forth 的查询 q", NEW, size=18)
        shapes, tops = phys_column(px, py, 8, BS, cw, ch, contents, gap=5)
        out += shapes
        top = tops[active]
        out += [mark_outline(px-3, top-3, cw*len(blocks[step])+6, ch+6),
                curve(208, 161, px-56, top+ch/2, ORANGE, bend=10, width=ACT_W)]
        for i, (phys, words) in enumerate(zip(PLACE_A, blocks)):
            y = 45+i*58
            lit = i <= step
            style = NEW if i==step else A if lit else FREE
            out.append(label(717, y+19, f"逻辑块 {i}", 16, INK if lit else MUTED, anchor="end"))
            out += slot_row(732, y, words if lit else [""]*len(words), 72, 38, style,
                            dashes=None if lit else HELD)
            if i == step:
                out.append(arrow(px+4*cw+5, tops[phys]+ch/2, 643, y+19, ORANGE, FLOW_W))
        if step==2:
            out += [arrow(863, 205, 863, 232)]
            out += node(694, 236, 334, 44, "10 个 token 的权重之和为 1", A, size=17)
        else:
            out += [label(860, 257, f"已读取 {sum(map(len,blocks[:step+1]))} 个 token 的键和值", 17, MUTED)]
        out.append(step_label(28, 261, f"{step+1} / 3    读物理块 {active}"))
        out_frames.append(out)
    put_frames("block-attention", 1040, 294, out_frames)


# --- logical blocks, block table, physical blocks --------------------------------

def paging_view(words, table, phys, new_slot=None, marks=(), step_text=None, W=1060, H=330):
    """Logical blocks on the left, the block table in the middle, physical blocks on the right.

    words: the tokens stored so far; table: list of (physical, filled);
    phys: physical block -> words; new_slot: (physical, index) drawn in NEW.
    The token count aligns with the request labels in two_requests.
    """
    out = []
    cw, ch, gap = 66, 30, 6
    lx, ly = 100, 44                     # logical blocks, the table's top
    tx = 420                             # block table
    px, py = 790, 40                     # physical blocks
    logical = chunks(words)
    out.append(label(lx + BS * cw / 2, 18, "逻辑块", 17, INK, "bold"))
    out.append(label(tx + 117, 18, "块表", 17, INK, "bold"))
    out.append(label(px + BS * cw / 2, 18, "物理块", 17, INK, "bold"))
    out.append(owner_label(lx, ly + 8, f"已缓存 {len(words)} 个 token", A))
    rows_y = []
    for k, part in enumerate(logical):
        y = ly + 30 + k * 30
        rows_y.append(y)
        new = None
        if new_slot and table[k][0] == new_slot[0]:
            new = new_slot[1]
        out += block(lx, y, part, BS, cw, 30, A, new=new)
        out.append(label(lx - 10, y + 15, f"逻辑块 {k}", 15, MUTED, anchor="end"))
    shapes, bottom = table_grid(tx, ly, [(k, p, n) for k, (p, n) in enumerate(table)],
                                widths=(78, 78, 78), mark=marks)
    out += shapes
    for k in range(len(logical)):
        out.append(guide(lx + BS * cw + 6, rows_y[k] + 15, tx - 6, rows_y[k] + 15))
    contents = {}
    for p, ws in phys.items():
        idx = new_slot[1] if new_slot and new_slot[0] == p else None
        contents[p] = (ws, A, idx)
    shapes, tops = phys_column(px, py, 8, BS, cw, ch, contents, gap=gap)
    out += shapes
    for k, (p, _) in enumerate(table):
        focus = k in marks
        out.append(arrow(tx + 238, rows_y[k]+15, px-54, tops[p]+ch/2,
                         ORANGE if focus else BLUE, ACT_W if focus else MAP_W))
        if focus:
            out.append(mark_outline(px-3, tops[p]-3, BS*cw+6, ch+6))
    if step_text:
        out.append(label(lx, H-68, step_text, 18, INK, "bold", "start"))
    return out


PAGING_LEFT = 14                         # centres paging_view; one value, so the two pages agree


def block_table():
    """The moment of block-attention: ten tokens in three blocks."""
    words = WORDS_A
    put("block-table", 1060, 330,
        paging_view(words, [(7, 4), (1, 4), (3, 2)],
                    {7: words[:4], 1: words[4:8], 3: words[8:10]}, marks={2}, step_text="逻辑块 2    →    物理块 3    →    只读前两个位置"), left=PAGING_LEFT)


# --- the paged attention kernel --------------------------------------------------

def paged_kernel():
    """Two access paths. A page-table lookup is not a per-token memory copy."""
    out = []
    for row, (title, stages) in enumerate([
        ("连续存放", [("起始位置", META), ("按偏移量定位", MODEL), ("读取相邻的键和值", A)]),
        ("分块存放", [("逻辑块  0、1、2", META), ("查块表", NEW), ("读取物理块  7、1、3", A)]),
    ]):
        y = 56+row*103
        out.append(label(130, y+29, title, 18, INK, "bold", "end"))
        for k, (name, style) in enumerate(stages):
            x = 156+279*k
            if k:
                out.append(arrow(x-56, y+29, x-6, y+29))
            out += node(x, y, 216, 58, name, style, size=18)
    out += brace(433, 932, 46, INK, "注意力 kernel", size=17, below=False)
    put("paged-kernel", 960, 232, out)


def paged_alloc():
    frames_out = [
        paging_view(WORDS_A[:7], [(7, 4), (1, 3)], {7: WORDS_A[:4], 1: WORDS_A[4:7]},
                    step_text="1 / 3    prefill 写入 7 个位置，块 1 还空一格"),
        paging_view(WORDS_A[:8], [(7, 4), (1, 4)], {7: WORDS_A[:4], 1: WORDS_A[4:8]},
                    new_slot=(1, 3), marks={1},
                    step_text="2 / 3    fathers 填满块 1，物理块号不变"),
        paging_view(WORDS_A[:9], [(7, 4), (1, 4), (3, 1)],
                    {7: WORDS_A[:4], 1: WORDS_A[4:8], 3: WORDS_A[8:9]},
                    new_slot=(3, 0), marks={2},
                    step_text="3 / 3    为 brought 分配块 3，新增一行映射"),
    ]
    put_frames("paged-alloc", 1060, 330, frames_out, left=PAGING_LEFT)


# --- two requests ---------------------------------------------------------------

def two_requests():
    """Requests A and B in interleaved physical blocks; the free-block list under the tables."""
    W, H = 1080, 362
    cw, ch, gap = 66, 30, 6
    lx, tx, px, py = 70, 380, 790, 44
    out = [label(lx + BS * cw / 2, 16, "逻辑块", 17, INK, "bold"),
           label(tx + 99, 16, "块表", 17, INK, "bold"),
           label(px + BS * cw / 2, 16, "物理块", 17, INK, "bold")]
    reqs = [("请求 A", WORDS_A[:9], [(7, 4), (1, 4), (3, 1)], A, 44),
            ("请求 B", WORDS_B, [(5, 4), (2, 2)], B, 214)]
    phys = {}
    rows = []
    for name, words, table, style, top in reqs:
        out.append(owner_label(lx, top + 8, name, style))
        shapes, _ = table_grid(tx, top, [(k, p, n) for k, (p, n) in enumerate(table)],
                               widths=(66, 66, 66))
        out += shapes
        for k, part in enumerate(chunks(words)):
            y = top + 30 + k * 30
            out += block(lx, y, part, BS, cw, 30, style)
            out.append(guide(lx + BS * cw + 6, y + 15, tx - 6, y + 15))
            phys[table[k][0]] = (part, style)
            rows.append((y + 15, table[k][0], style))
    shapes, tops = phys_column(px, py, 8, BS, cw, ch, phys, gap=gap)
    out += shapes
    for y, p, style in rows:
        out.append(arrow(tx + 198 + 4, y, px - 54, tops[p] + ch / 2, style[1], MAP_W))
    fy = 322
    out.append(label(tx - 12, fy + 16, "空闲块列表", 16, INK, "bold", anchor="end"))
    out += free_list(tx, fy, [0, 4, 6])
    for p in (0, 4, 6):
        out.append(rect(px-3, tops[p]-3, BS*cw+6, ch+6, "none", ORANGE, width=2.2, dash=GUIDE))
    put("two-requests", W, H, out, left=22)


# --- utilisation ---------------------------------------------------------------

def paged_waste():
    """Group blocks by owner to compare the same 16 GiB at C's arrival."""
    x, unit, h = 148, 54, 54
    out = brace(x+3, x+16*unit-3, 44, INK, "KV cache 可用显存 16 GiB", 18, below=False)
    for y, caption in [(55, "按上限预留"), (155, "按需分配")]:
        out.append(label(x-19, y+h/2, caption, 18, INK, "bold", "end"))
    for i, owner in enumerate(REQ):
        name = "ABC"[i]
        if i < 2:
            start = x+8*i*unit
            out += slot(start, 55, 2*unit, h, f"{name}  2 GiB", owner, size=17, weight="bold")
            out += slot(start+2*unit, 55, 6*unit, h, f"留给 {name} 的 6 GiB", reserved(owner),
                        size=17, color=owner[1], dash=HELD)
        out += slot(x+2*i*unit, 155, 2*unit, h, f"{name}  2 GiB", owner, size=17, weight="bold")
    out += slot(x+6*unit, 155, 10*unit, h, "可分配 10 GiB", FREE, size=18, weight="bold")
    put("paged-waste", 1040, 228, out)


# --- block size ----------------------------------------------------------------

def block_size():
    """Keep slot widths fixed so the unused tail can be compared directly."""
    labels = [(A, "21 个 token 的键和值"), (INTERNAL, "空位")]
    out = legend((1060-legend_width(labels,16))/2, 21, labels, 16)
    for size_b, y in ((4, 66), (16, 156)):
        count = -(-21//size_b)
        out.append(label(153, y+22, f"每块 {size_b} 个 token", 17, INK, "bold", "end"))
        x = 174
        for b in range(count):
            for i in range(size_b):
                style = A if b*size_b+i < 21 else INTERNAL
                out += slot(x+i*21, y, 21, 44, "", style)
            out.append(block_outline(x, y, size_b*21, 44))
            x += size_b*21+10
        out.append(label(886, y+22, f"{count} 块，空 {count*size_b-21} 格", 17, INK, "bold", "start"))
    put("block-size", 1060, 225, out)


# --- the same prompt stored once per sample (no-sharing) ------------------------------

def no_sharing():
    """Two contiguous chunks, one per sample; the outline marks the prompt stored twice."""
    W = 1000
    cw, ch = 60, 38
    lab = 84
    row_w = (7 + 3 + 3) * cw + 30
    x0 = (W - (lab + row_w)) / 2 + lab
    top, pitch = 54, 65
    out = []
    for r, words in enumerate(SAMPLES):
        y = top + r * pitch
        out.append(owner_label(x0 - 14, y + ch / 2, f"样本 A{r + 1}", A, anchor="end"))
        parts = [(PROMPT, A, None), (words, A, None), ([""] * 2, reserved(A), HELD), "…",
                 ([""], reserved(A), HELD)]
        shapes, _, right = run(x0, y, cw, ch, parts)
        out += shapes
        out.append(group_outline(x0, y, right - x0, ch, A))
    out.append(mark_outline(x0 - 7, top - 9, 7 * cw + 7, pitch + ch + 18))
    out += brace(x0, x0+7*cw, 39, INK, "同一段输入，保存了两份", size=17, below=False)
    out += brace(x0+7*cw+6, x0+10*cw, 39, INK, "不同的回答", size=17, below=False)
    put("no-sharing", W, top + pitch + ch + 18, out, left=10)


# --- two samples, one set of physical blocks (shared-prompt, block-cow) ------------

def sharing_view(samples, phys, refs, copy=None, caption=""):
    """Samples A1, A2: logical blocks | block table | physical blocks with reference counts.

    samples: two dicts with name, blocks (words per logical block), table
    [(physical, filled)], marks (changed rows), new (logical block, slot) or None.
    phys: physical block -> (words, new slot or None). refs: physical block -> count.
    copy: (source, target) physical blocks, drawn as an arrow labelled 复制.
    """
    W, H = 1060, 296
    cw, ch, gap = 62, 24, 4
    lx, tx, tw_ = 84, 356, 60
    px, py = 696, 34
    out = [label(lx + BS * cw / 2, 16, "逻辑块", 17, INK, "bold"),
           label(tx + 1.5 * tw_, 16, "块表", 17, INK, "bold"),
           label(px + BS * cw / 2, 16, "物理块", 17, INK, "bold")]
    contents = {p: (words, A, new) for p, (words, new) in phys.items()}
    shapes, tops = phys_column(px, py, 8, BS, cw, ch, contents, gap=gap)
    out += shapes
    disc_x = px + BS * cw + 22
    out.append(label(disc_x, 16, "引用计数", 15, INK, "bold"))
    for p, n in refs.items():
        out += refcount(disc_x, tops[p] + ch / 2, n, ORANGE if p!=7 else INK)
    if copy:
        src, dst = copy
        ex = disc_x + 38
        out.append(elbow([(disc_x + 16, tops[src] + ch / 2), (ex, tops[src] + ch / 2),
                          (ex, tops[dst] + ch / 2), (disc_x + 16, tops[dst] + ch / 2)],
                         INK, ACT_W))
        out.append(label(ex + 8, (tops[src] + tops[dst]) / 2 + ch / 2, "复制", 16, INK, "bold",
                         anchor="start"))
    rh = 24
    for sample, top, off in zip(samples, (44, 150), (-4, 4)):
        out.append(owner_label(lx, top + 8, sample["name"], A))
        shapes, _ = table_grid(tx, top, [(k, p, n) for k, (p, n) in enumerate(sample["table"])],
                               widths=(tw_, tw_, tw_), mark=sample["marks"], rh=rh)
        out += shapes
        for k, words in enumerate(sample["blocks"]):
            y = top + rh + k * rh
            new = sample["new"][1] if sample["new"] and sample["new"][0] == k else None
            out += block(lx, y, words, BS, cw, rh, A, new=new)
            out.append(label(lx - 10, y + rh / 2, f"逻辑块 {k}", 15, MUTED, anchor="end"))
            out.append(guide(lx + BS * cw + 6, y + rh / 2, tx - 6, y + rh / 2))
            phys_no = sample["table"][k][0]
            active = k in sample["marks"]
            out.append(arrow(tx+3*tw_+4, y+rh/2, px-46, tops[phys_no]+ch/2+off,
                             ORANGE if active else BLUE, ACT_W if active else MAP_W))
    if caption:
        out.append(label(530, H-16, caption, 18, INK, "bold"))
    return W, H, out


def put_sharing(name, states, left=-10):
    """Frames with one canvas."""
    frames_out, size = [], None
    for state in states:
        W, H, out = sharing_view(**state)
        size = (W, H)
        frames_out.append(out)
    if len(frames_out) == 1:
        put(name, *size, frames_out[0], left=left)
    else:
        put_frames(name, *size, frames_out, left=left)


def two_samples(table2=None, marks2=(), words2=None, new2=None, table1=None, marks1=(),
                words1=None, new1=None):
    """The state of A1 and A2 on the shared prompt; the changed sample passes its parts."""
    first = ["Four", "score", "and", "seven"]
    second = ["years", "ago", "our"]
    s1 = dict(name="样本 A1", blocks=[first, words1 or second],
              table=table1 or [(7, 4), (1, 3)], marks=marks1, new=new1)
    s2 = dict(name="样本 A2", blocks=[first, words2 or second],
              table=table2 or [(7, 4), (1, 3)], marks=marks2, new=new2)
    return [s1, s2]


FIRST = ["Four", "score", "and", "seven"]
SECOND = ["years", "ago", "our"]


def shared_prompt():
    put_sharing("shared-prompt", [dict(
        samples=two_samples(), phys={7: (FIRST, None), 1: (SECOND, None)}, refs={7: 2, 1: 2},
        caption="块 7 已满，块 1 还有一个空位")])


def block_cow():
    f1 = dict(samples=two_samples(), phys={7: (FIRST, None), 1: (SECOND, None)},
              refs={7: 2, 1: 2}, caption="1 / 3    块 1 有两个引用，两个样本都需要它的最后一格")
    f2 = dict(samples=two_samples(table1=[(7, 4), (3, 4)], marks1={1},
                                  words1=SECOND + ["fathers"], new1=(1, 3)),
              phys={7: (FIRST, None), 1: (SECOND, None), 3: (SECOND + ["fathers"], 3)},
              refs={7: 2, 1: 1, 3: 1}, copy=(1, 3),
              caption="2 / 3    A1 复制块 1，在副本中写入 fathers")
    f3 = dict(samples=two_samples(table1=[(7, 4), (3, 4)], words1=SECOND + ["fathers"],
                                  table2=[(7, 4), (1, 4)], marks2={1},
                                  words2=SECOND + ["mothers"], new2=(1, 3)),
              phys={7: (FIRST, None), 1: (SECOND + ["mothers"], 3),
                    3: (SECOND + ["fathers"], None)},
              refs={7: 2, 1: 1, 3: 1},
              caption="3 / 3    块 1 只剩一个引用，A2 直接写入 mothers")
    put_sharing("block-cow", [f1, f2, f3])


if __name__ == "__main__":
    kv_blocks()
    block_attention()
    block_table()
    paged_kernel()
    paged_alloc()
    two_requests()
    paged_waste()
    block_size()
    no_sharing()
    shared_prompt()
    block_cow()
