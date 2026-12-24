# 各ページの最初に読む。図の見た目と、推定値の記録（ダッシュボードと CI の検査が読む）をそろえる。
library(ggplot2)

reticulate::use_python(".venv/bin/python", required = TRUE)

# SVG にして、日本語の文字はブラウザのフォントで描かせる（CI に日本語フォントを入れずに済む）。
knitr::opts_chunk$set(dev = "svglite", fig.width = 7, fig.height = 3.6)

col_main <- "#2a78d6"
col_second <- "#eb6834"

theme_set(
  theme_minimal(base_size = 12) +
    theme(
      panel.grid.minor = element_blank(),
      panel.grid.major = element_line(colour = "#e5e4e0", linewidth = 0.3),
      axis.text = element_text(colour = "#52514e"),
      plot.title.position = "plot",
      legend.position = "top",
      legend.justification = "left"
    )
)

# 推定値を _results/<key>.json に書く。index.qmd が読んで表にし、scripts/check_results.py が範囲を確かめる。
record <- function(key, ...) {
  recorded <<- list(...) # ページの「ひとことで言うと」が読む
  dir.create("_results", showWarnings = FALSE)
  jsonlite::write_json(
    recorded,
    file.path("_results", paste0(key, ".json")),
    auto_unbox = TRUE, digits = NA, pretty = TRUE
  )
}

# 結果を、統計を習っていない人にも分かる言葉で言い直す。ページとダッシュボードのカードが使う。
# 増減の向きは expect の範囲（check_results.py）で守られているので、文に書いてよい。
plain_result <- function(key, r) {
  pct <- function(log_diff) sprintf("%.0f%%", 100 * abs(exp(log_diff) - 1)) # 対数の差を % に直す
  unsure <- if (isTRUE(abs(r$estimate) < 1.96 * r$se)) "ただし誤差の幅が広く、本当は差が無い可能性も残る。" else ""
  text <- switch(key,
    "did" = sprintf("最低賃金が上がった郡では、働く10代の人数が、上がらなかった場合より約%s少なかったと見積もられる。", pct(r$estimate)),
    "did-staggered" = sprintf("正当防衛を広く認める法律ができた州では、殺人が、法律が無かった場合より約%s多かったと見積もられる。", pct(r$estimate)),
    "did-continuous" = sprintf("たばこ税を引き上げた州では、1人あたりのたばこの消費が、引き上げなかった場合より約%s少なかったと見積もられる。", pct(r$estimate)),
    "synth" = sprintf("テロが本格化した1970年以降、バスク地方の1人あたりの GDP は、テロが無かった場合より平均で約%.0fドル低かったと見積もられる。ただし、ほかの地方で同じ計算をしても、同じくらい目立つ差が出ることがあるので、テロの影響だとは言い切れない。", 1000 * abs(r$estimate)),
    "panel-counterfactual" = sprintf("スイスの自治体では、外国人の帰化を認めるかどうかを、住民投票ではなく議会が決めるようにすると、1年間に帰化する外国人の割合が約%.1fポイント高くなったと見積もられる。", r$estimate),
    "local-projections" = sprintf("政策金利が1ポイント上がると、2年後の GDP ギャップ（実際の GDP と、設備や人手を無理なく使ったときの GDP との差）は約%.1fポイント下がると見積もられる。ただし、分析に使う時期によって結果は変わる。", abs(r$estimate)),
    "rd" = sprintf("米国の上院選で民主党がぎりぎりで勝つと、次に同じ議席を争う選挙での得票率は、ぎりぎりで負けた場合より約%.0fポイント高くなると見積もられる。", r$estimate),
    "rd-boundary" = sprintf("作ったデータで確かめると、「奨学金で学力が平均5点上がる」という正解に対して、位置を使う方法の推定値は%.1f点だった。距離だけを使う方法は、境界の曲がり角の近くで大きくずれた。", r$estimate),
    "iv" = sprintf("たばこの価格が1%%上がると、買われる量は約%.1f%%減ると見積もられる。", abs(r$estimate)),
    "iv-covariates" = sprintf("近くに大学があったから進学した人では、進学すると賃金が約%s高くなると見積もられる。ただし誤差の幅はとても広く、%s高いだけかもしれないし、%.0f倍ほどかもしれない。", pct(r$estimate), pct(r$ci[1]), exp(r$ci[2])),
    "shift-share" = sprintf("中国からの輸入が、働き手1人あたり1,000ドル増えると、製造業で働く人の割合が約%.2fポイント下がると見積もられる。", abs(r$estimate)),
    "matching" = sprintf("職業訓練を受けた人の年収は、受けなかった場合より約%sドル高かったと見積もられる。", format(round(r$estimate, -2), big.mark = ",")),
    "dml" = sprintf("会社の年金制度（401(k)）に加入できる世帯は、加入できない場合より、金融資産が約%sドル多かったと見積もられる。", format(round(r$estimate, -2), big.mark = ",")),
    "causal-forest" = sprintf("お金の授業をした高校では、お金の知識のテストの点が、授業をしなかった高校より平均で約%.0f点高かった。どんな生徒によく効くのかは、はっきりしなかった。", r$estimate),
    "sensitivity" = sprintf("村や性別などをそろえて比べると、暴力で負傷した人は、平和を支持する度合いが、0から1の目盛りで約%.1f高かった。調べていない別の要因があっても、それで説明できる割合が、負傷したかどうかと平和への態度のどちらについても、残りの個人差の約%.0f%%未満なら、この差は0にならない。", r$estimate, 100 * r$rv),
    "lee-bounds" = sprintf("職業訓練の対象に選ばれても選ばれなくても働いていた人では、選ばれると、4年目の週の稼ぎが約%sから約%sの範囲で増えると見積もられる。誤差の幅まで入れると、効果が無い可能性も残る。", pct(r$lower), pct(r$upper)),
    "conjoint" = sprintf("作ったデータで確かめたところ、候補者の公約を「経済成長」から「子育て支援」に変えると、選ばれる割合が約%.0fポイント上がった（正解は8ポイント）。", 100 * r$estimate),
    "list-experiment" = sprintf("1991年の米国の白人のうち、黒人の指導者が差別の是正策を求めることに腹を立てる人は、約%.0f%%いたと見積もられる。", 100 * r$estimate),
    "mrp" = sprintf("作ったデータで確かめると、1,500人の全国調査に、関連する別の政策への賛否を調べた大きな調査を組み合わせて、100の選挙区の賛成率を平均%.0fポイントのずれで推定できた。1,500人の答えを区ごとに集計しただけでは、ずれは平均%.0fポイントだった。", 100 * r$estimate, 100 * r$split),
    "predicted-labels" = sprintf("反対票を投じた議員の発言は、賛成票の議員の発言より、補助金に反対する文の割合が高い。その差は、機械学習の分類をそのまま使うと約%.0fポイントしか出なかった。300文だけ人が読んで補正すると約%.0fポイントになり、全文を人が読んだときの値（約%.0fポイント）に近づいた。", 100 * r$naive, 100 * r$estimate, 100 * r$all_human),
    stop("plain_result() に ", key, " の文がありません")
  )
  paste0(text, if (!key %in% c("iv-covariates", "lee-bounds")) unsure)
}
