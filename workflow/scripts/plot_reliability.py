if __name__ == "__main__":

    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    try:
        import UCSmpl
        style = 'ucs_light'
    except:
        style = 'default'

    print(style)


    net_load_df = pd.read_csv(snakemake.input.net_load, 
                              parse_dates=True, 
                              index_col='BeginDate'
                              )

    net_load_df = net_load_df.resample('D').sum().loc[:snakemake.config['end_date']]

    net_load_df.to_csv(snakemake.output.daily_load)

    ebr_thresh = snakemake.config['Elevated Blackout Risk']
    hbr_thresh = snakemake.config["Higher Blackout Risk"]

    ebr_days = (~net_load_df[net_load_df>ebr_thresh].isna()).sum()
    hbr_days = (~net_load_df[net_load_df>hbr_thresh].isna()).sum()

    risk_days = pd.DataFrame({'ebr_days': ebr_days, 'hbr_days': hbr_days})
    risk_days.to_csv(snakemake.output.risk_days, index_label='series')

    native_col = 'NativeLoad'
    net_col = f"NetLoad{snakemake.config['osw_capacity']}MW"

    def pct_reduction(days):
        if days[native_col] == 0:
            return "n/a"
        return f"{100 * (days[native_col] - days[net_col]) / days[native_col]:.0f}% reduction"

    arrow = r"$\rightarrow$"
    risk_text = (
        f"Days above threshold (without {arrow} with {snakemake.config['osw_capacity']:,} MW offshore wind)\n"
        f"Elevated or higher (>{ebr_thresh:,} MWh): {ebr_days[native_col]} {arrow} {ebr_days[net_col]} ({pct_reduction(ebr_days)})\n"
        f"Higher (>{hbr_thresh:,} MWh): {hbr_days[native_col]} {arrow} {hbr_days[net_col]} ({pct_reduction(hbr_days)})"
    )

    with plt.style.context(style):
        if "ucs" in style:
            UCSmpl.set_company_fonts()
        
        width_pixels = 1500
        width = 10 # inches
        height = 6 # inches
        dpi = width_pixels/width

        fig, ax = plt.subplots(figsize=(width,height))

        net_load_df.plot(ax=ax, zorder=10, color={native_col:'tab:blue', net_col:'tab:orange'})

        ax.fill_between(x = net_load_df.index, y1=ebr_thresh, y2=hbr_thresh, 
                        color='gold', alpha=0.5, label='Elevated Blackout Risk')
        ax.fill_between(x = net_load_df.index, y1=hbr_thresh, y2=hbr_thresh+snakemake.config['y_exceed'], 
                        color='crimson', alpha=0.5, label='Higher Blackout Risk')

        ax.set_ylim(snakemake.config['y_min'], hbr_thresh+snakemake.config['y_exceed'])
        ax.set_xlabel('')
        ax.legend(frameon=False)

        ax.text(0.98, 0.03, risk_text, transform=ax.transAxes, ha='right', va='bottom',
                fontsize=9, zorder=20, bbox=dict(facecolor='white', alpha=0.85, edgecolor='none'))
        plt.tight_layout()

        if "ucs" in style:
            UCSmpl.apply_ucs_fonts(ax, labelsize=16, titlesize=20)
            # add a UCS watermark with adjusted fontsize and location.
            UCSmpl.add_copyright_watermark(fig, fontsize=10, x=0.98, y=0.01)
        plt.savefig(snakemake.output.reliability_figure, dpi=dpi)