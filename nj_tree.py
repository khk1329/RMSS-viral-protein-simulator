
import os
import numpy as np
import pandas as pd
import networkx as nx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from adjustText import adjust_text
from Bio.Phylo.TreeConstruction import DistanceMatrix, DistanceTreeConstructor
from Bio import Phylo

LOG = print

DRAW_BG_FULL_GRAPH = True

LEAF_NODE_SIZE = 90
INNER_NODE_SIZE = 22

UNROOTED_FIGSIZE = (16, 12)

DRAW_ROOTED_MIDPOINT = True
ROOTED_FIGSIZE = (15, 11)

DRAW_UNROOTED = False

TREE_DATA_WORKBOOK = "NJ_tree_data.xlsx"

LEAF_LABEL_FONT = 13
LEAF_LABEL_OFFSET = 0.10
LEAF_LABEL_WRAP_WIDTH = 24

ROOTED_LABEL_FONT = 18

SHOW_MIDPOINT = True
STAR_SIZE = 170
STAR_COLOR = "#ff4d4d"
STAR_EDGE = "black"
STAR_ALPHA = 0.95

DRAW_EDGE_LENGTH_LABELS = False
EDGE_LABEL_FONT = 6

def load_distance_table(csv_path):
    df = pd.read_csv(csv_path)

    req = {"InputName", "TargetName", "Distance"}
    if not req.issubset(df.columns):
        raise ValueError(f"CSV must contain {req}")

    df = df[df["InputName"] != df["TargetName"]].copy()
    df["Distance"] = pd.to_numeric(df["Distance"], errors="coerce")
    df = df[df["Distance"].notna()]

    if df.empty:
        raise ValueError("No valid rows after filtering.")

    return df

def pairwise_mean_for_cycle(dfin, cyc=None):
    sub = dfin.copy()

    if cyc is not None:
        sub = sub[sub["Cycle"] == cyc].copy()

    if sub.empty:
        return pd.DataFrame(columns=["pair", "Distance"])

    sub["pair"] = sub.apply(
        lambda r: tuple(sorted([str(r["InputName"]), str(r["TargetName"])])),
        axis=1
    )

    return sub.groupby("pair", as_index=False)["Distance"].mean()


def build_nodes_and_D(pairs):
    taxa = sorted(
        set([a for (a, b) in pairs["pair"]] + [b for (a, b) in pairs["pair"]])
    )

    idx = {t: i for i, t in enumerate(taxa)}
    n = len(taxa)

    if n < 3:
        raise ValueError("Need at least 3 taxa for NJ.")

    D = np.full((n, n), np.nan, float)
    np.fill_diagonal(D, 0.0)

    for (u, v), d in pairs[["pair", "Distance"]].itertuples(index=False):
        i, j = idx[u], idx[v]

        if np.isfinite(d):
            D[i, j] = D[j, i] = float(d)

    G_full = nx.Graph()

    for (u, v), d in pairs[["pair", "Distance"]].itertuples(index=False):
        if np.isfinite(d):
            G_full.add_edge(u, v, weight=float(d))

    comps = list(nx.connected_components(G_full))

    for comp in comps:
        sub = G_full.subgraph(comp).copy()
        sp = dict(nx.all_pairs_dijkstra_path_length(sub, weight="weight"))

        for u in sp:
            for v in sp[u]:
                i, j = idx[u], idx[v]
                D[i, j] = D[j, i] = float(sp[u][v])

    finite = D[np.isfinite(D)]
    big = (np.max(finite) * 1.25) if finite.size else 1.0
    D[~np.isfinite(D)] = big

    return taxa, D, G_full


def biophylo_to_nx(tree):
    Gt = nx.Graph()
    counter = [0]
    clade_to_name = {}

    def name_of(clade):
        if clade.name:
            clade_to_name[clade] = clade.name
            return clade.name

        counter[0] += 1
        nm = f"NJ_inner_{counter[0]}"
        clade_to_name[clade] = nm
        return nm

    def add_edges(clade):
        u = name_of(clade)
        Gt.add_node(u)

        for ch in clade.clades:
            v = name_of(ch)
            Gt.add_node(v)

            w = ch.branch_length if ch.branch_length is not None else 0.0
            Gt.add_edge(u, v, weight=float(w))

            add_edges(ch)

    add_edges(tree.root)

    return Gt, clade_to_name


def _edge_len_between(parent, child):
    if hasattr(child, "branch_length") and child.branch_length is not None:
        return float(child.branch_length)

    if hasattr(parent, "branch_length") and parent.branch_length is not None:
        return float(parent.branch_length)

    return 0.0


def compute_midpoint_xy(tree, clade_to_name, pos_xy):
    terms = tree.get_terminals()

    if len(terms) < 2:
        nm = clade_to_name.get(tree.root)

        if nm in pos_xy:
            return pos_xy[nm]

        return (0.0, 0.0)

    best = (-1.0, None, None)

    for i, a in enumerate(terms):
        for b in terms[i + 1:]:
            d = float(tree.distance(a, b))

            if d > best[0]:
                best = (d, a, b)

    total, a, b = best
    half = total * 0.5

    path = tree.trace(a, b)
    acc = 0.0

    for k in range(len(path) - 1):
        p, q = path[k], path[k + 1]
        L = _edge_len_between(p, q)

        if acc + L >= half:
            frac = (half - acc) / (L if L > 0 else 1e-12)

            pn, qn = clade_to_name[p], clade_to_name[q]
            x1, y1 = pos_xy[pn]
            x2, y2 = pos_xy[qn]

            return (x1 + frac * (x2 - x1), y1 + frac * (y2 - y1))

        acc += L

    x1, y1 = pos_xy[clade_to_name[a]]
    x2, y2 = pos_xy[clade_to_name[b]]

    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def wrap_label(s, width=24, sep="_"):
    if not isinstance(s, str):
        s = str(s)

    if sep not in s:
        return s

    parts = s.split(sep)
    lines = []
    cur = ""

    for p in parts:
        token = (sep if cur else "") + p

        if len(cur + token) > width:
            if cur:
                lines.append(cur)
                cur = p
            else:
                lines.append(p)
                cur = ""
        else:
            cur += token

    if cur:
        lines.append(cur)

    return "\n".join(lines)


def _leaf_labeler(clade):
    return clade.name if clade.is_terminal() else None


def _branch_labeler(clade):
    bl = getattr(clade, "branch_length", None)

    if bl is None:
        return ""

    return f"{bl:.4f}"


def remove_top_right_border_keep_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.spines["bottom"].set_visible(True)
    ax.spines["left"].set_visible(True)

    ax.tick_params(
        top=False,
        right=False,
        labeltop=False,
        labelright=False
    )


def run_nj_draw_and_save_rooted_midpoint(pairs, title_suffix, outfile_png):
    taxa, D, _ = build_nodes_and_D(pairs)

    tri = [[float(D[i, j]) for j in range(i + 1)] for i in range(len(taxa))]
    dm = DistanceMatrix(taxa, tri)

    tree = DistanceTreeConstructor().nj(dm)

    tree.root_at_midpoint()
    tree.ladderize()

    for cl in tree.find_clades(order="preorder"):
        if cl.is_terminal() and cl.name:
            cl.name = wrap_label(cl.name, LEAF_LABEL_WRAP_WIDTH)

    fig = plt.figure(figsize=ROOTED_FIGSIZE)
    ax = fig.add_subplot(111)

    branch_labels = _branch_labeler if DRAW_EDGE_LENGTH_LABELS else None

    Phylo.draw(
        tree,
        do_show=False,
        axes=ax,
        branch_labels=branch_labels,
        label_func=_leaf_labeler
    )

    for txt in ax.texts:
        txt.set_fontsize(ROOTED_LABEL_FONT)

    ax.set_title(
        f"Neighbor-joining tree rooted at midpoint"
        f"{' ' + title_suffix if title_suffix else ''}",
        fontsize=15
    )

    remove_top_right_border_keep_axes(ax)

    plt.tight_layout()
    plt.savefig(
        outfile_png,
        dpi=350,
        bbox_inches="tight",
        pad_inches=0.6
    )
    plt.close(fig)

    LOG(f"✅ Saved rooted midpoint: {outfile_png}")


def run_nj_draw_and_save(pairs, title_suffix, outfile_png):
    taxa, D, G_full = build_nodes_and_D(pairs)

    tri = [[float(D[i, j]) for j in range(i + 1)] for i in range(len(taxa))]
    dm = DistanceMatrix(taxa, tri)

    tree = DistanceTreeConstructor().nj(dm)

    G_nj, clade_to_name = biophylo_to_nx(tree)

    pos = nx.kamada_kawai_layout(G_nj, weight="weight")

    leaf_names = set(taxa)
    inner_names = [n for n in G_nj.nodes() if n not in leaf_names]

    fig, ax = plt.subplots(figsize=UNROOTED_FIGSIZE)

    if DRAW_BG_FULL_GRAPH:
        pos_bg = {t: pos[t] for t in taxa if t in pos}

        nx.draw(
            G_full,
            pos_bg,
            with_labels=False,
            node_color="lightgray",
            edge_color="lightgray",
            alpha=0.22,
            node_size=60,
            ax=ax
        )

    nx.draw_networkx_edges(
        G_nj,
        pos,
        edgelist=G_nj.edges(),
        edge_color="red",
        width=2.8,
        ax=ax
    )

    nx.draw_networkx_nodes(
        G_nj,
        pos,
        nodelist=list(leaf_names),
        node_color="skyblue",
        node_size=LEAF_NODE_SIZE,
        linewidths=0.8,
        edgecolors="white",
        alpha=0.95,
        ax=ax
    )

    if inner_names:
        nx.draw_networkx_nodes(
            G_nj,
            pos,
            nodelist=inner_names,
            node_color="0.75",
            node_size=INNER_NODE_SIZE,
            linewidths=0.0,
            alpha=0.8,
            ax=ax
        )

    texts = []

    for n in leaf_names:
        if n not in pos:
            continue

        x, y = pos[n]

        r = np.sqrt(x**2 + y**2)

        if r > 0:
            dx = (x / r) * LEAF_LABEL_OFFSET
            dy = (y / r) * LEAF_LABEL_OFFSET
        else:
            dx, dy = 0.0, 0.0

        texts.append(
            ax.text(
                x + dx,
                y + dy,
                wrap_label(n, LEAF_LABEL_WRAP_WIDTH),
                fontsize=LEAF_LABEL_FONT,
                fontweight="bold",
                ha="center",
                va="center",
                bbox=dict(
                    boxstyle="round,pad=0.28",
                    fc="white",
                    ec="0.65",
                    alpha=0.92
                )
            )
        )

    adjust_text(
        texts,
        ax=ax,
        expand=(1.8, 2.0),
        force_text=0.9,
        force_points=0.6,
        arrowprops=dict(
            arrowstyle="-",
            lw=0.6,
            color="0.45",
            alpha=0.75,
            shrinkA=8,
            shrinkB=8
        )
    )

    if DRAW_EDGE_LENGTH_LABELS:
        edge_labels = {
            (u, v): f"{d.get('weight', 0.0):.3f}"
            for u, v, d in G_nj.edges(data=True)
        }

        nx.draw_networkx_edge_labels(
            G_nj,
            pos,
            edge_labels=edge_labels,
            font_size=EDGE_LABEL_FONT,
            bbox=dict(
                boxstyle="round,pad=0.08",
                fc="white",
                ec="none",
                alpha=0.65
            ),
            label_pos=0.42,
            ax=ax
        )

    if SHOW_MIDPOINT:
        try:
            xm, ym = compute_midpoint_xy(tree, clade_to_name, pos)

            ax.scatter(
                [xm],
                [ym],
                marker="*",
                s=STAR_SIZE,
                c=STAR_COLOR,
                alpha=STAR_ALPHA,
                edgecolors=STAR_EDGE,
                linewidths=0.7,
                zorder=10
            )

        except Exception as e:
            LOG(f"⚠️ Could not mark the midpoint: {e}")

    ax.set_title(
        f"Neighbor-joining tree"
        f"{' ' + title_suffix if title_suffix else ''}",
        fontsize=15
    )

    ax.axis("off")

    plt.savefig(
        outfile_png,
        dpi=350,
        bbox_inches="tight",
        pad_inches=0.7
    )
    plt.close(fig)

    LOG(f"✅ Saved unrooted NJ tree: {outfile_png}")


def select_tree_cycles(cycles, interval=None, max_points=None):
    cycles = sorted(set(int(c) for c in cycles))
    if not cycles:
        return []
    first, last = cycles[0], cycles[-1]
    if not interval or interval <= 0:
        return [first, last] if first != last else [last]
    chosen = [c for c in cycles if c % interval == 0]
    chosen = sorted(set(chosen) | {first, last})
    if max_points and len(chosen) > max_points:
        step = (len(chosen) - 1) / (max_points - 1)
        picked = {chosen[min(len(chosen) - 1, int(round(i * step)))] for i in range(max_points)}
        chosen = sorted(picked | {first, last})
    return chosen

GIF_MAX_WIDTH = 1200

def save_tree_animation(saved_pngs, out_dir, frame_ms=900):
    made = []
    try:
        from PIL import Image
    except ImportError:
        LOG("⚠️ Pillow is missing, so the NJ tree animation was skipped.")
        return made

    def cycle_of(path):
        name = os.path.basename(path)
        marker = "_cycle_"
        if marker not in name:
            return None
        try:
            return int(name.rsplit(marker, 1)[1].split(".")[0])
        except ValueError:
            return None

    styles = ([("NJ_unrooted_distance_style", "unrooted")] if DRAW_UNROOTED else []) \
        + ([("NJ_rooted_midpoint", "rooted_midpoint")] if DRAW_ROOTED_MIDPOINT else [])
    for prefix, label in styles:
        frames = sorted(
            ((cycle_of(path), path) for path in saved_pngs
             if os.path.basename(path).startswith(prefix) and cycle_of(path) is not None),
            key=lambda item: item[0],
        )
        if len(frames) < 2:
            continue
        images = []
        try:
            for _cycle, path in frames:
                with Image.open(path) as picture:
                    frame_image = picture.convert("RGB").copy()
                frame_image.thumbnail((GIF_MAX_WIDTH, GIF_MAX_WIDTH), Image.LANCZOS)
                images.append(frame_image)
            width = max(image.width for image in images)
            height = max(image.height for image in images)
            padded = []
            for image in images:
                if image.size == (width, height):
                    padded.append(image)
                    continue
                canvas = Image.new("RGB", (width, height), "white")
                canvas.paste(image, ((width - image.width) // 2, (height - image.height) // 2))
                padded.append(canvas)
            out_gif = os.path.join(out_dir, f"NJ_{label}_cycles.gif")
            padded[0].save(out_gif, save_all=True, append_images=padded[1:], duration=frame_ms, loop=0)
            made.append(out_gif)
            LOG(f"✅ Saved NJ tree animation ({len(padded)} cycles): {out_gif}")
        except Exception as error:
            LOG(f"⚠️ Failed to build the NJ tree animation: {error}")
    return made

def _directional_lookup(sub):
    has_similarity = "BestSimilarityPercent" in sub.columns
    table = {}
    for row in sub.itertuples(index=False):
        key = (str(row.InputName), str(row.TargetName))
        distance = float(row.Distance)
        similarity = float(getattr(row, "BestSimilarityPercent")) if has_similarity else None
        seen = table.setdefault(key, [])
        seen.append((distance, similarity))
    merged = {}
    for key, values in table.items():
        distances = [d for d, _s in values]
        similarities = [s for _d, s in values if s is not None]
        merged[key] = (
            sum(distances) / len(distances),
            (sum(similarities) / len(similarities)) if similarities else None,
        )
    return merged


def newick_of(tree):
    import io
    handle = io.StringIO()
    Phylo.write(tree, handle, "newick")
    return handle.getvalue().strip()


def nj_tree_for_pairs(pairs):
    taxa, D, _ = build_nodes_and_D(pairs)
    tri = [[float(D[i, j]) for j in range(i + 1)] for i in range(len(taxa))]
    tree = DistanceTreeConstructor().nj(DistanceMatrix(taxa, tri))
    tree.root_at_midpoint()
    tree.ladderize()
    return taxa, D, tree


def save_tree_data_workbook(df, matrix_cycles, out_dir, source_csv):
    out_path = os.path.join(out_dir, TREE_DATA_WORKBOOK)
    has_cycle = "Cycle" in df.columns
    cycles = sorted(set(int(c) for c in df["Cycle"])) if has_cycle else [None]

    pair_rows = []
    for cyc in cycles:
        sub = df if cyc is None else df[df["Cycle"] == cyc]
        directional = _directional_lookup(sub)
        means = pairwise_mean_for_cycle(df, cyc)
        for (first, second), mean_distance in means[["pair", "Distance"]].itertuples(index=False):
            forward = directional.get((first, second), (None, None))
            backward = directional.get((second, first), (None, None))
            pair_rows.append({
                "Cycle": cyc,
                "Taxon_1": first,
                "Taxon_2": second,
                "Distance_1to2": forward[0],
                "Distance_2to1": backward[0],
                "Distance_mean_used_for_tree": mean_distance,
                "Similarity_1to2": forward[1],
                "Similarity_2to1": backward[1],
            })

    readme_rows = [
        ("Source file", os.path.basename(source_csv)),
        ("Written at", pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")),
        ("Distance", "1 - BestSimilarityPercent / 100"),
        ("Distance used for the tree", "mean of the two directions (A->B and B->A)"),
        ("Tree method", "Neighbor-joining (Bio.Phylo DistanceTreeConstructor), rooted at midpoint, ladderized"),
        ("Missing pairs", "filled with the shortest path through observed pairs; still-missing values get 1.25x the largest observed distance"),
        ("pair_distances", "every cycle in the run"),
        ("matrix_cycle_N / newick", "the cycles that were drawn"),
    ]

    try:
        with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
            pd.DataFrame(readme_rows, columns=["Item", "Value"]).to_excel(
                writer, sheet_name="README", index=False)
            pd.DataFrame(pair_rows).to_excel(writer, sheet_name="pair_distances", index=False)

            newick_rows = []
            for cyc in matrix_cycles:
                pairs = pairwise_mean_for_cycle(df, cyc)
                if pairs.empty:
                    continue
                try:
                    taxa, D, tree = nj_tree_for_pairs(pairs)
                except ValueError as error:
                    LOG(f"⚠️ Cycle {cyc}: tree data not written ({error}).")
                    continue
                matrix = pd.DataFrame(D, index=taxa, columns=taxa)
                name = "matrix" if cyc is None else f"matrix_cycle_{cyc}"
                matrix.to_excel(writer, sheet_name=name[:31])
                newick_rows.append({"Cycle": cyc, "Taxa": len(taxa), "Newick": newick_of(tree)})
            if newick_rows:
                pd.DataFrame(newick_rows).to_excel(writer, sheet_name="newick", index=False)
    except ImportError:
        LOG("⚠️ openpyxl is missing, so the tree data workbook was not written. Install it with 'pip install openpyxl' and run again.")
        return None
    except Exception as error:
        LOG(f"⚠️ Failed to write the tree data workbook: {error}")
        return None

    LOG(f"✅ Saved tree data: {out_path}")
    return out_path


def build_nj_trees(csv_path, out_dir=None, log=None, cycle_interval=None, max_time_points=None,
                   only_cycles=None, skip_existing=False, make_animation=True,
                   drop_incomplete_cycles=True, write_data=None):
    global LOG
    if log is not None:
        LOG = log

    if out_dir is None:
        out_dir = os.path.dirname(csv_path)
    os.makedirs(out_dir, exist_ok=True)

    df = load_distance_table(csv_path)
    saved = []
    drawn_cycles = []

    def draw(pairs, suffix, tag):
        out_png = os.path.join(out_dir, f"NJ_unrooted_distance_style{tag}.png")
        out_root = os.path.join(out_dir, f"NJ_rooted_midpoint{tag}.png")
        wanted = ([out_png] if DRAW_UNROOTED else []) + ([out_root] if DRAW_ROOTED_MIDPOINT else [])
        if skip_existing and wanted and all(os.path.isfile(path) for path in wanted):
            saved.extend(wanted)
            return

        if DRAW_UNROOTED:
            run_nj_draw_and_save(pairs, suffix, out_png)
            saved.append(out_png)

        if DRAW_ROOTED_MIDPOINT:
            run_nj_draw_and_save_rooted_midpoint(pairs, suffix, out_root)
            saved.append(out_root)

    if "Cycle" in df.columns:
        df["Cycle"] = pd.to_numeric(df["Cycle"], errors="coerce")
        df = df[df["Cycle"].notna()]
        df["Cycle"] = df["Cycle"].astype(int)

        if drop_incomplete_cycles and not df.empty:
            per_cycle = df.groupby("Cycle")["CaseTag"].nunique() if "CaseTag" in df.columns \
                else df.groupby("Cycle").size()
            if len(per_cycle):
                full = int(per_cycle.max())
                complete = set(int(c) for c, n in per_cycle.items() if int(n) >= full)
                dropped = sorted(set(int(c) for c in per_cycle.index) - complete)
                if dropped:
                    LOG(f"NJ tree: {len(dropped)} incomplete cycle(s) left out "
                        f"(the run did not finish them for every case; last complete cycle: {max(complete)}).")
                df = df[df["Cycle"].isin(complete)]

        if df.empty:
            LOG("⚠️ No cycle has every case in it, so no NJ tree was drawn.")
            return saved

        if only_cycles is not None:
            available = set(int(c) for c in df["Cycle"].tolist())
            targets = [int(c) for c in only_cycles if int(c) in available]
        else:
            targets = select_tree_cycles(df["Cycle"].tolist(), cycle_interval, max_time_points)
        if cycle_interval and only_cycles is None:
            LOG(f"NJ tree cycles: {', '.join(str(c) for c in targets)}")

        for cyc in targets:
            pairs = pairwise_mean_for_cycle(df, cyc)

            if pairs.empty:
                LOG(f"⚠️ Cycle {cyc}: no pairs.")
                continue

            draw(pairs, f"(cycle {cyc})", f"_cycle_{cyc}")
            drawn_cycles.append(cyc)
    else:
        draw(pairwise_mean_for_cycle(df, None), "", "")
        drawn_cycles.append(None)

    if write_data is None:
        write_data = make_animation
    if write_data and drawn_cycles:
        workbook = save_tree_data_workbook(df, drawn_cycles, out_dir, csv_path)
        if workbook:
            saved.append(workbook)

    if make_animation:
        saved.extend(save_tree_animation(saved, out_dir))
    return saved


if __name__ == "__main__":
    from tkinter import Tk, filedialog

    Tk().withdraw()
    selected = filedialog.askopenfilename(
        title="Select best_summary(_cycles).csv",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
    )

    if not selected:
        raise SystemExit("No file selected.")

    build_nj_trees(selected)
