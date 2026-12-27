# -*- coding: utf-8 -*-
"""把超过 1 MB 的大文件拆成 900,000 字节的分片并生成 sha256 校验清单。

公司代理限制单次上传 ~1MB，所以原文件不入库（.gitignore 排除），
Git 仓库保存 large-files/ 下的分片，逐片 commit + push。
克隆后由 scripts/restore_large_files.py 重组并校验。

分片必须被 .gitattributes 的 `large-files/**/*.bin binary` 覆盖，
否则 core.autocrlf=true 会把无 NUL 的分片当文本做行尾转换、静默改坏。

去重复用：目标文件若与清单中已有文件 sha256 相同（典型场景是按集数
改名后的副本），只追加一条指向原分片的别名条目，不再重复切割上传。
restore 脚本对别名条目无感知——它只按 parts 列表还原。

用法（python 不在 PATH，用绝对路径）：
  D:\\software\\python31210\\install\\python.exe scripts\\split_large_files.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
CHUNK_ROOT = ROOT / "large-files"
MANIFEST_PATH = CHUNK_ROOT / "manifest.json"
CHUNK_SIZE = 900_000  # 小于 1,000,000 字节，给传输留余量

TARGETS = [
    Path("01眉山：一个母亲和两个儿子-程夫人的育儿秘籍.mp4"),
    Path("02一举成名：欧阳修的那场误会.mp4"),
    Path("03苏轼的跌宕人生：从天才到流放.mp4"),
    Path("03a苏轼：逆境中的熔炉.mp4"),
    Path("03aa少年苏轼的第一堂课.mp4"),
    Path("04苏轼的转折点：党争、悲痛与退让.mp4"),
    Path("05明月几时有-苏轼和王弗.m4a"),
    Path("06苏轼：风雨中的政治与人生.mp4"),
    Path("07乌台诗案造就苏东坡.m4a"),
    Path("07乌台诗案：一份权威的历史报告.mp4"),
    Path("08黄州：苏轼死了，苏东坡活了.mp4"),
    Path("09苏轼：为何两党都不讨好？.mp4"),
    Path("10苏轼在杭州：贬谪官员的城市守护传奇.mp4"),
    Path("11苏轼在惠州：半生漂泊与旷达.mp4"),
    Path("12苏轼最后的岁月：流放与北归.mp4"),
    Path("20大宋情景喜剧：苏轼与文坛神话-苏小妹佛印.mp4"),
    Path("41苏轼与永恒的西湖：一场诗意之旅.mp4"),
    Path("42苏轼：苦难铸就的伟大.mp4"),
    Path("43“芳草”的真正含义：苏轼历史纪录片.mp4"),
    Path("44苏轼：密州出猎，千古江城子.mp4"),
    Path("45苏轼的千古绝唱：明月背后的动人故事.mp4"),
    Path("46苏轼的风暴：《定风波》背后的故事.mp4"),
    Path("47蕲水清泉寺的顿悟.mp4"),
    Path("48苏轼的浴火重生.mp4"),
    Path("49观察者效应：苏轼与庐山.mp4"),
    Path("50苏轼与春江晚景.mp4"),
    Path("51解码苏轼《赠刘景文》.mp4"),
    Path("55苏轼：文化偶像的磨炼与辉煌.mp4"),
    Path("561057年科举悬案：苏轼的杜撰.mp4"),
    Path("70大文豪与禅师的“一屁”.mp4"),
    Path("71苏轼的逆境人生与精神遗产.mp4"),
    Path("72僧人、文豪与消失的烧猪.mp4"),
    Path("73无量禅床：苏轼与佛印的智慧交锋.mp4"),
    Path("74苏轼的贬谪与禅意：寻找真实自我.mp4"),
    Path("81苏东坡的熔炉：天才、流放与涅槃.mp4"),
    Path("82苏轼：流放的熔炉与不朽传奇的诞生.mp4"),
    Path("83苏东坡的涅槃之路.mp4"),
    Path("84贬谪的熔炉：悲剧如何铸就苏东坡.mp4"),
    Path("85苏轼的悖论：流放中的坚韧.mp4"),
    Path("86导师的悖论：苏轼与苏门四学士.mp4"),
    Path("90一门三杰：苏家如何震惊京城.mp4"),
    Path("91夜雨之约：苏轼与苏辙的兄弟情.mp4"),
    Path("92明月系手足：苏轼与苏辙的真实故事.mp4"),
    Path("93徐州重逢：七年相思，百日相伴.mp4"),
    Path("94乌台诗案：以官赎兄.mp4"),
    Path("94a乌台诗案：当文字成为武器.mp4"),
    Path("95苏轼与苏辙：生死手足情.mp4"),
    Path("96雷州诀别：兄弟此生最后一面.mp4"),
    Path("97夜雨未竟之约：苏轼与苏辙.mp4"),
    Path("98苏轼生命中的三位女性.mp4"),
    Path("99苏轼的指路明灯：程夫人与王弗.mp4"),
    Path("13_kouboshipin/苏轼与王弗_插画口播.mp4"),
    Path("13_kouboshipin/audio/narration.wav"),
    Path("13_kouboshipin/assets/simkai.ttf"),
    Path("21苏东坡与东坡肉：一块猪肉的千年传奇.mp4"),
    Path("100苏轼与王闰之：廿五载风雨相伴.mp4"),
    Path("101苏轼：一肚皮不合时宜，唯朝云识我.mp4"),
    Path("102两大文坛巨匠：苏轼与欧阳修.mp4"),
    Path("103初见星光：苏轼与梅尧臣.mp4"),
    Path("104苏轼与曾巩：三十载君子之交.mp4"),
    Path("104苏轼与王安石：政敌与知己.mp4"),
    Path("105苏轼与佛印：跨越世俗的友谊.mp4"),
    Path("106苏轼与四学士：不一样的知己.mp4"),
    Path("107天才之战：苏轼与王安石.mp4"),
    Path("108乌台诗案：险些将苏轼推向死刑的审判.mp4"),
    Path("109乌台诗案中的三位救命恩人.mp4"),
    Path("110名字“苏东坡”背后的同行者.mp4"),
    Path("111苏轼与范纯仁：君子之交.mp4"),
    Path("112苏轼：宋代政治、诗歌与实用主义.mp4"),
    Path("113黄州的烟火气：苏轼的布衣朋友.mp4"),
    Path("114元祐党争：苏轼与洛党.mp4"),
    Path("115苏轼与司马光：政见相左，惺惺相惜.mp4"),
    Path("116苏轼与章惇：从生死交到终极宽恕.mp4"),
    Path("117苏轼的熔炉：宿敌、背叛者与绝境逢生.mp4"),
    Path("118流放的讽刺：苏轼的文化巅峰.mp4"),
    Path("119苏轼与东坡肉：一块猪肉的跌宕人生.mp4"),
    Path("120苏轼与东坡豆腐.mp4"),
    Path("121苏轼与东坡羹：野菜里的清欢.mp4"),
    Path("122苏轼：文人美食家与寻常生活里的诗人.mp4"),
    Path("123坚韧的美食家：苏轼贬谪途中的寻味之旅.mp4"),
    Path("124苏轼与惠州羊脊骨：残骨中寻清欢.mp4"),
    Path("125苏轼与儋州生蚝：海南流放中的美食发现.mp4"),
    Path("05a苏轼的两种思念：悼亡妻与念兄弟.mp4"),
    Path("106a酝酿的风暴：苏轼与谢景温弹劾案.mp4"),
    Path("110a宁可食无肉：苏轼、惠觉禅师与竹.mp4"),
    Path("113a流放的胜利：苏轼的韧性之旅-黄州事如春梦了无痕.mp4"),
    Path("115a苏轼和文同.mp4"),
    Path("115b苏轼与文同：令人喷饭.mp4"),
    Path("115c袜材归子瞻.mp4"),
    Path("苏轼与寒具（馓子）.mp4"),
    Path("苏轼的蜜酒实验.mp4"),
    Path("东坡行迹_九分钟/东坡行迹.mp4"),
    Path("东坡行迹_九分钟/mix.wav"),
    Path("东坡行迹_四分半/东坡行迹_双倍速.mp4"),
    Path("东坡行迹_四分半/东坡行迹_四分半.mp4"),
    Path("东坡行迹_四分半/重录/东坡行迹_重录版.mp4"),
    Path("东坡行迹_四分半/重录/去配乐前备份_20261211_142855.mp4"),
    Path("东坡行迹_四分半/重录/替换前备份_20261211_142302.mp4"),
    Path("东坡行迹_四分半/重录/独立旁白.wav"),
    Path("东坡行迹_四分半/重录/配乐混音.wav"),
    Path("22a江城子：跨越千年的爱与痛之梦.mp4"),
    Path("东坡行迹_四分半/重录/东坡行迹_重录版v2_云扬.mp4"),
    Path("东坡行迹_四分半/重录/东坡行迹_重录版v3_云扬贴原节奏.mp4"),
    Path("东坡行迹_四分半/重录/东坡行迹_重录版v4_云扬逐字对齐.mp4"),
    Path("东坡行迹_四分半/重录/独立旁白_v2.wav"),
    Path("东坡行迹_四分半/重录/独立旁白_v3.wav"),
    Path("东坡行迹_四分半/重录/独立旁白_v4.wav"),
    Path("东坡行迹_四分半/重录/配乐混音_v2.wav"),
    Path("东坡行迹_四分半/重录/配乐混音_v3.wav"),
    Path("东坡行迹_四分半/重录/配乐混音_v4.wav"),
    Path("21a《刑赏忠厚之至论》.mp4"),
    Path("21b《江上看山》（《南行集》）.mp4"),
    Path("21c《喜雨亭记》.mp4"),
    Path("21d《超然台记》.mp4"),
    Path("46a《永遇乐・彭城夜宿燕子楼》.mp4"),
    Path("99a少年知己，十年伉俪：苏轼与王弗.mp4"),
    Path("99b三苏背后的女人：程夫人的精神遗产.mp4"),
    Path("103a苏轼和词人张先.mp4"),
    Path("46b《黄楼赋》.mp4"),
    Path("46c《湖州谢上表》引发乌台诗案.mp4"),
    Path("46d《卜算子・黄州定慧院寓居作》.mp4"),
    Path("46e《西江月・世事一场大梦》.mp4"),
    Path("46f《水龙吟・次韵章质夫杨花词》.mp4"),
    Path("47a《黄州寒食诗二首》.mp4"),
    Path("47b《前赤壁赋》.mp4"),
    Path("47c《后赤壁赋》.mp4"),
    Path("47d《记承天寺夜游》.mp4"),
    Path("51a《石钟山记》.mp4"),
    Path("52a《食荔枝二首》.mp4"),
    Path("52b《儋耳夜书》.mp4"),
    Path("52c《记游松风亭》.mp4"),
    Path("52d《六月二十日夜渡海》.mp4"),
    Path("52e《自题金山画像》.mp4"),
    Path("128苏轼和同年蒋之奇的故事.mp4"),
    Path("129苏轼和宜兴（古称为阳羡）的故事.mp4"),
    Path("130苏轼和鲜于子骏.mp4"),
    Path("131苏轼的百步洪.mp4"),
    Path("132道士张天骥《放鹤亭记》.mp4"),
    Path("133苏轼与王巩的传奇友谊.mp4"),
    Path("134苏轼与黄庭坚.mp4"),
    Path("135苏轼与秦观的一生羁绊.mp4"),
    Path("136苏轼与晁补之.mp4"),
    Path("137张耒与苏轼的师生情缘.mp4"),
    Path("138陈师道与苏轼.mp4"),
    Path("139李廌.mp4"),
    Path("140诗僧参寥.mp4"),
    Path("141苏轼与商丘.mp4"),
    Path("142张方平与苏轼.mp4"),
    Path("143跨越时光的知己：苏轼与刁约.mp4"),
    Path("144同守直道：苏轼与陈舜俞的同道之谊.mp4"),
    Path("145患难见真情：苏轼与王诜.mp4"),
    Path("146苏轼与王氏兄弟的跨世情谊.mp4"),
    Path("147苏轼与范镇：跨越四代的忘年交.mp4"),
    Path("148无形的纽带：苏轼与宋仁宗.mp4"),
    Path("149宋英宗赵曙.mp4"),
    Path("150宋神宗赵顼.mp4"),
    Path("151曹皇后（慈圣光献太后）.mp4"),
    Path("152宋哲宗赵煦.mp4"),
    Path("153高太后（宣仁圣烈皇后.mp4"),
    Path("154宋徽宗赵佶.mp4"),
    Path("155长子苏迈.mp4"),
    Path("156苏轼与苏迨.mp4"),
    Path("157第三子苏过.mp4"),
    Path("158第四子苏遁.mp4"),
    Path("159孙子苏箪.mp4"),
    Path("160苏轼与孙子苏符.mp4"),
    Path("161南宋时期的苏轼后裔.mp4"),
    Path("162苏轼与李清臣.mp4"),
    Path("163杭州上司陈襄.mp4"),
    Path("164坚定友谊李常.mp4"),
    Path("165紫髯翁孙觉：历经烈火考验的友谊.mp4"),
    Path("166快哉亭张怀民在黄州.mp4"),
    Path("167苏轼与陈公弼.mp4"),
    Path("168苏轼与陈慥：跨越二十年的患难知音.mp4"),
    Path("169苏轼与朱寿昌：五十年寻母与知己.mp4"),
    Path("170苏轼与李之仪：逆境中锻造的生死之交.mp4"),
    Path("171程彝仲.mp4"),
    Path("172苏轼与安国寺：静坐自省与知足之道.mp4"),
    Path("173苏轼与沈括：告密传说背后的真相.mp4"),
    Path("174真正的知遇：韩琦与苏轼.mp4"),
    Path("175妻弟王元直.mp4"),
    Path("176王弗的叔父王庆源.mp4"),
    Path("177堂兄苏子明.mp4"),
    Path("178苏轼与吴复古：患难中的忘年之交.mp4"),
    Path("179上官彝：未曾谋面的神交.mp4"),
    Path("180苏轼与毕仲举：一封黄州来信.mp4"),
    Path("181邻居潘丙郭遘古耕道东坡三友.mp4"),
    Path("182王齐愈王齐万兄弟.mp4"),
    Path("183徐君猷：贬谪岁月的一道光.mp4"),
    Path("184钱塘主簿陈师仲.mp4"),
    Path("185杭州故人王复张弼.mp4"),
    Path("186学士误我：苏轼与辩才的龙井情谊.mp4"),
    Path("187杨绘：诗酒与患难铸就的情谊.mp4"),
    Path("188老友马正卿.mp4"),
]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> None:
    CHUNK_ROOT.mkdir(parents=True, exist_ok=True)
    existing: dict[str, dict] = {}
    if MANIFEST_PATH.exists():
        old = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        existing = {f["target"]: f for f in old.get("files", [])}

    entries: list[dict] = []
    seen_sha: dict[str, dict] = {}
    # 尚未被任何 TARGETS 认领的旧条目（按 sha 索引），用于识别"改名"：
    # 本地文件改了名但字节没变时，沿用旧分片、把清单条目的 target 改成新名字，
    # 而不是把同样的内容再切一遍、再上传几百个分片。
    unclaimed = {f["sha256"]: dict(f) for f in existing.values()}

    for relative in TARGETS:
        source = ROOT / relative
        target = relative.as_posix()
        if not source.exists():
            print(f"警告: 跳过不存在的目标 {target}")
            continue
        data = source.read_bytes()
        digest = sha256(data)

        if digest in seen_sha:
            original = seen_sha[digest]
            entries.append(
                {
                    "target": target,
                    "size": len(data),
                    "sha256": digest,
                    "duplicateOf": original["target"],
                    "parts": original["parts"],  # 指向同一组分片，不重复入库
                }
            )
            print(f"{target}: 与 {original['target']} 字节相同，复用分片")
            continue

        reused = existing.get(target)
        if reused and reused["sha256"] == digest:
            entries.append(reused)
            seen_sha[digest] = reused
            unclaimed.pop(digest, None)
            print(f"{target}: 内容未变，沿用已有 {len(reused['parts'])} 个分片")
            continue

        renamed = unclaimed.pop(digest, None)
        if renamed:
            old_target = renamed["target"]
            renamed["target"] = target
            entries.append(renamed)
            seen_sha[digest] = renamed
            print(f"{target}: 由 {old_target} 改名而来，沿用已有 {len(renamed['parts'])} 个分片")
            continue

        file_dir = CHUNK_ROOT / relative.parent / f"{relative.name}.parts"
        file_dir.mkdir(parents=True, exist_ok=True)
        for old_part in file_dir.glob("part-*.bin"):
            old_part.unlink()

        parts = []
        for index, offset in enumerate(range(0, len(data), CHUNK_SIZE)):
            chunk = data[offset : offset + CHUNK_SIZE]
            part_path = file_dir / f"part-{index:03d}.bin"
            part_path.write_bytes(chunk)
            parts.append(
                {
                    "path": part_path.relative_to(ROOT).as_posix(),
                    "size": len(chunk),
                    "sha256": sha256(chunk),
                }
            )

        entry = {"target": target, "size": len(data), "sha256": digest, "parts": parts}
        entries.append(entry)
        seen_sha[digest] = entry
        print(f"{target}: {len(data)} 字节 -> {len(parts)} 个分片")

    # 本地已删除、也没有改名目标接管的旧条目：清单里去掉，分片目录一并清理，
    # 否则仓库会永久保留一批谁也还原不了的分片。
    for leftover in unclaimed.values():
        for part in leftover.get("parts", []):
            part_dir = (ROOT / part["path"]).parent
            if part_dir.exists():
                for stale in part_dir.glob("part-*.bin"):
                    stale.unlink()
                part_dir.rmdir()
        print(f"清理: {leftover['target']} 已不存在，移除清单条目与分片")

    manifest = {"version": 1, "chunkSize": CHUNK_SIZE, "files": entries}
    MANIFEST_PATH.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"清单: {MANIFEST_PATH.relative_to(ROOT).as_posix()}（{len(entries)} 个目标）")


if __name__ == "__main__":
    main()