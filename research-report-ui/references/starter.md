# 把已写好的材料排成单栏 HTML

仅用于适合这套结构的短文、对照或简报。需要自由叙述、多张图表、互动图、Word、PDF 或已有模板时，按 [报告指南](report.md) 直接制作。网页视觉选型单独使用 [网页视觉指南](interface.md)，不需要调用本脚本。

在本 Skill 目录下运行，或将输入和脚本换成绝对路径。使用 Python 3 标准库，输出父目录需存在，目标已存在时停止。

~~~sh
python3 scripts/compose.py assets/example.json --out /tmp/report-example.html
~~~

默认输出与显式传入 --view report 相同。生成文件内嵌 [文章样式](../assets/report.css)，打开后即可顺读和打印。数据里的比较项会生成静态对照表，条件和解释同时可见。旧版的 explore 与 compare 只为兼容指定这些参数的原有调用保留，不根据内容或“交互式报告”自动选择。

## 最小输入

~~~json
{
  "sample": true,
  "label": "试点记录",
  "title": "等待主要发生在哪一步？",
  "summary": "等待集中在登记前，观察时段有限。",
  "summary_refs": ["A"],
  "sources": [{"id":"A","title":"观察记录","locator":"片段 03"}],
  "sections": [
    {"title":"登记前出现队列","body":"同一时段有多人同时到达。","note":"下一轮需要分别记录进入和离开队列的时刻。","refs":["A"]}
  ]
}
~~~

- 真实材料替换全部示例后移除 sample 或设为 false。status 可填版本或范围。label 为项目或刊物名。所有文案均为纯文本，HTML 自动转义。
- sections 至少一条。title 和 body 必填，换行分段。note 是可选短评。若有可核对的逐字原话，可在章节加 quote 对象，必须有 text、by、refs 三项，分别为原话、署名和非空来源编号数组。原话在前，正文紧跟解释。
- sources 通过 id 关联。id 为 1–20 位字母、数字、连字符或下划线。locator 写页码或记录，url 可选已有 HTTP(S) 链接。refs 与 summary_refs 是来源编号数组。文末只列被引用的来源。生成器检查关联，真实性仍要回查材料。
- comparison 可省略。完整格式见 [虚构示例](../assets/example.json)。title 为表题，metric 为指标名，unit 为单位，caption 可交代分母和口径。after 为插表位置，0 在导语后，1 在第一章后，依此类推。至少两项 items，首项为基线。每项含 name、数值 value、条件或投入 cost、解释 reason 与可选 refs。百分率单位用 %，输入 0–100 的数。差值按未舍入值相减，以百分点显示。显示最多两位小数。涉及不同分母、区间或微小差值时按实际口径另排。
