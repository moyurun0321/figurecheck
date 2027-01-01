"""Keep legends inside the plotting area, including in standalone exports."""


def fit_legend_width(fig):
    from matplotlib.backends.backend_agg import RendererAgg

    # Measure before constrained layout can shrink the axes to make room for the legend.
    renderer = None
    for ax in fig.axes:
        legend = ax.get_legend()
        if legend is None or not legend.get_texts():
            continue
        if renderer is None:
            renderer = RendererAgg(1, 1, fig.dpi)
        unit = renderer.points_to_pixels(legend.get_texts()[0].get_fontsize())
        furniture = (legend.handlelength + legend.handletextpad +
                     2 * (legend.borderpad + legend.borderaxespad)) * unit
        budget = max(unit, ax.bbox.width * .65 - furniture)
        for text in legend.get_texts():
            if text.get_window_extent(renderer).width <= budget:
                continue
            label = text.get_text()
            # An abbreviated label must not leave a dangling math delimiter.
            text.set_parse_math(False)
            lo, hi = 0, len(label)
            while lo < hi:
                mid = (lo + hi + 1) // 2
                text.set_text(label[:mid].rstrip() + "...")
                if text.get_window_extent(renderer).width <= budget:
                    lo = mid
                else:
                    hi = mid - 1
            text.set_text(label[:lo].rstrip() + "...")
