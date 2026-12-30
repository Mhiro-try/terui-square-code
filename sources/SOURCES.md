# 数据来源与许可

仓库内的输入数据以原样附带；请遵守各数据集自身的许可文件。仓库自身的说明、脚本、试验字根键表和生成结果，不改变第三方数据的许可条件。

| 文件 | 来源 | 许可/说明 |
|---|---|---|
| `ids_lv1.txt` | [yi-bai/ids](https://github.com/yi-bai/ids) | MIT；版权与许可文本见 `ids-license.txt` |
| `general-standard-characters.txt` | [jaywcjlove/table-of-general-standard-chinese-characters](https://github.com/jaywcjlove/table-of-general-standard-chinese-characters) 的 `data/characters.txt` | 来源仓库 MIT；许可文本见 `common-characters-license.txt`。本项目取其前 3500 字作为试验输入，不声称该文件是官方原始发布件 |
| `makemeahanzi-dictionary.txt` | [skishore/makemeahanzi](https://github.com/skishore/makemeahanzi) 的 `dictionary.txt` | Unihan/CJKlib 衍生数据；适用条款见 `makemeahanzi-COPYING.txt` 和 `makemeahanzi-LGPL.txt` |
| `makemeahanzi-graphics.txt` | [skishore/makemeahanzi](https://github.com/skishore/makemeahanzi) 的 `graphics.txt` | Arphic 衍生数据；适用条款见 `makemeahanzi-COPYING.txt` 和 `makemeahanzi-APL/` |

克隆时使用的上游版本：

```text
yi-bai/ids: 2f5edf58fe49e4a0dcaba73097756c5f0172da07
jaywcjlove/table-of-general-standard-chinese-characters: ea539bfb164946a7aa71048954ac2bd4833098e7
skishore/makemeahanzi: 00a40192cc20ebf7d44fcd2978fba3a72cee798a
```

`generate.py` 仅依赖 Make Me a Hanzi 图形数据做几何估算；这种估算不是经过审定的笔画分类。本项目生成的码表不得被误认为上述数据源发布或认可的内容。
