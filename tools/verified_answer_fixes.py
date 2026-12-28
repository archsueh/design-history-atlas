#!/usr/bin/env python3
"""Verified answer-text / stem / page overrides for specific deduplicated records.

Applied at the end of load_and_dedupe() in build_private_preview.py so that
re-running tools/export_bank_data.py does not resurrect OCR-mangled structures.
Each override is keyed by the stable question id and matched against sourceDocId.
All corrections are checked against the original scanned PDF pages of e7fdb836c0
(sha256 prefix e7fdb836c0); stems keep their original pre-override dedupe id.
"""


VERIFIED_ANSWER_OVERRIDES = {
    "sq-b324095ba1861f82": {
        "sourceDocId": "e7fdb836c0",
        "answerText": "中国古代的家具设计有着非常悠久的历史。历代家具各具特色，并自成体系，且具有强烈的民族风格。\n其中，最典型的是古雅精美的明式家具，明式家具以其造型美观、用材考究、制作精美的特色而著称于世。\n明式家具的艺术特色主要表现在材质方面的色泽美、纹理美、气味美；造型艺术方面简洁优美的造型与合理功能相结合的特点；在装饰艺术方面的雕刻表现手法等。\n（1）材质的艺术性：用材考究是明式家具的一个突出特点。明式家具多选用名贵的木材，这些材质对家具的造型结构和外观具有很大影响。\n①色泽美：明式家具的颜色纯净透亮，经过打磨、烫蜡之后，呈现一种赏心悦目的琥珀似的暖色调。\n②纹理美：明式家具的选材，不论是纵切纹和横切纹都很活泼、自然。形态千变万化，给人以一种自由、奔放的联想。\n③气味美：在木材中一般都含有一些沁人心脾的树脂，给人一种愉快的气氛。\n④表面形态之美：木材家具随着时间的推移，不断接受空气的氧化，人手的抚摩等因素而使家具的表面形态呈现一种全新的视觉感受效果。\n（2）造型的艺术性\n①结构方面：明式家具的设计更讲求严密的比例关系和适宜的尺度，精巧的制造工艺美给人以适用的喜悦。\n②明式家具的造型美：简练优美的造型与合理的功能是明式家具的重要特征。造型上特别注重线条的运用。\n（3）装饰的艺术性\n①结构部件装饰：明式家具的每一部件对家具的整体作用都很科学、合理，既能使家具本身坚固持久，又可获得装饰和美化家具的艺术效果。\n②线脚装饰：对家具的某一部件进行的纯装饰手法，对家具的结构并无作用，但线脚在很大程度上增加了家具的优美、柔和之感。\n③雕刻装饰：雕刻手法以浮雕最为常用。雕刻题材广泛，刀法线条流畅，生动形象极富生气。",
        "sourcePage": 37,
        "sourceLocator": "PDF p.37；OCR p0037",
        "sourceRefs": [{"docId": "e7fdb836c0", "page": 37}, {"docId": "e7fdb836c0", "page": 38}],
    },
    "sq-559da9b9a01287ee": {
        "sourceDocId": "e7fdb836c0",
        "question": "斝",
        "answerText": "斝是温酒器。其形状和爵相似，有柱而无流无尾，不便饮用，容量比爵大。斝的应用多在商代，至周已少见。",
    },
    "sq-3411a248d090d04e": {
        "sourceDocId": "e7fdb836c0",
        "question": "觚",
        "answerText": "觚是饮酒器。觚的形状细长，底宽，腰细，侈口成喇叭花状，造型十分优美。觚形在商代早期是矮而粗，商代晚期变为高而细。",
    },
    "sq-2eb6f8c71a95645b": {
        "sourceDocId": "e7fdb836c0",
        "answerText": "爵是饮酒和温酒的器皿。它圆腹，口部前有流，后有尾。左侧有一鋬，便于提取。口缘有两柱，是为了便于取用。",
    },
    "sq-57f52b38384efd4f": {
        "sourceDocId": "e7fdb836c0",
        "answerText": "白陶是商代制陶工艺中一种特殊的产品。它是用高岭土制成。器形有壶、罍、觯、卣、簋等。雕刻有饕餮纹、夔纹、回纹等。装饰上基本和青铜器相似。",
    },
    "sq-439187b380f98a55": {
        "sourceDocId": "e7fdb836c0",
        "question": "夔纹",
        "answerText": "夔纹是一种近似龙纹的怪兽纹，常见于商代铜器纹饰中。或以两夔相对，组成一个饕餮纹；或仅作饕餮纹的附饰。",
    },
    "sq-e25ae1a86440a2cc": {
        "sourceDocId": "e7fdb836c0",
        "question": "甗",
        "answerText": "甗是一种烹饪器物。全器分两个组成部分，上部为甑，是用以盛食物的；下部如鬲，是用以煮水的。如妇好三联甗，是在商代妇好墓发现的一件大型复合炊煮器。",
    },
    "sq-305e08b3a9ebff6a": {
        "sourceDocId": "e7fdb836c0",
        "question": "觯",
        "answerText": "觯是古代饮酒器，形似尊而小，或有盖，是中国古代传统礼器中的一种，作盛酒用。流行于商朝晚期和西周早期。圆腹，敞口，圈足，像一种小瓶。青铜器中匀称的觯有两类，一类是扁体的，一类是圆体的，此两类器商代晚期和西周早期皆有，后者且沿用至东周。",
    },
    "sq-2ce78d8e702ea269": {
        "sourceDocId": "e7fdb836c0",
        "question": "鬲",
        "answerText": "鬲是煮粥的器物。鬲的造型中的空足是为了扩大器体接触火的面积，便于加热，以提高实用效能。它的器型的演变，大体最早呈纵深式，以后向横宽式发展。",
        "sourcePage": 13,
        "sourceLocator": "PDF p.13；OCR p0013",
        "sourceRefs": [{"docId": "e7fdb836c0", "page": 13}, {"docId": "e7fdb836c0", "page": 14}],
    },
    "sq-1f5bb968b01ddd6e": {
        "sourceDocId": "e7fdb836c0",
        "question": "虢季子白盘",
        "answerText": "虢季子白盘是商周时期盛水器，晚清时期出土于宝鸡，现收藏于中国国家博物馆，是镇馆之宝。盘形奇特，似一大浴缸，长约82厘米，宽约82.7厘米，高约41.3厘米，为圆角长方形，四曲尺形足，口大底小，略呈放射形，使器物避免了粗笨感。四壁各有两只衔环兽首耳，口沿饰一圈窃曲纹，下为波带纹。盘内底部有铭文111字，讲述虢国的子白奉命出战，荣立战功，周王为其设宴庆功，并赐弓马之物，虢季子白因而作盘以为纪念。铭文语言洗练，字体端庄，是金文中的书家法本。",
    },
    "sq-45125381a88d8282": {
        "sourceDocId": "e7fdb836c0",
        "question": "鍪",
        "answerText": "鍪是一种锅，扁圆腹，圜底，敛颈而口沿外张，流畅的曲线轮廓，造型优美。鍪的肩腹交接处附有环耳，有的对称，有的一大一小，有的则仅有一耳，变化多样。耳上常饰以叶脉纹。",
    },
    "sq-bfd2685282e6777b": {
        "sourceDocId": "e7fdb836c0",
        "answerReplacements": [["鼎、高等食器三足", "鼎、鬲等食器三足"], ["鼎、翠等柱状足", "鼎、斝等柱状足"], ["方鼎白大", "方鼎巨大"], ["与殷塘时期", "与殷墟时期"], ["青铜婴除平底型的以外，还出现了袋足翠", "青铜斝除平底型的以外，还出现了袋足斝"], ["触、尊、瓶、鼻等圈足器", "觚、尊、瓿、罍等圈足器"], ["半封顶袋足杰，后侧有一大黎可执，在本期内颜具特色。桑皆狭唇高颈有肩", "半封顶袋足盉，后侧有一大鋬可执，在本期内颇具特色。罍皆狭唇高颈有肩"], ["小口体呈悬弧形的两种", "小口体呈悬瓠形的两种"], ["以粗的勾曲回旋的线条构成", "以粗犷的勾曲回旋的线条构成"], ["二里冈上层尊、鼻等器肩上已有高浮雕的晒首装饰", "二里冈上层尊、罍等器肩上已有高浮雕的牺首装饰"]],
    },
    "sq-b80caccc6f4d6cce": {
        "sourceDocId": "e7fdb836c0",
        "answerReplacements": [["灯盘中的烛钰就是用以插烛的。没有烛钰的则是用蜡饼", "灯盘中的烛钎就是用以插烛的。没有烛钎的则是用蜡饼"]],
    },
    "sq-99503bf3f118f0b7": {
        "sourceDocId": "e7fdb836c0",
        "answerReplacements": [["酒器中的，通常做成象生形", "酒器中的彝，通常做成象生形"], ["更接近实用的要求\n(2）装饰方面", "更接近实用的要求。\n(2）装饰方面"], ["兽面纹（即餐餐）为主题", "兽面纹（即饕餮）为主题"]],
    },
    "sq-80b634b9b50098c8": {
        "sourceDocId": "e7fdb836c0",
        "answerReplacements": [["以餐餐作为主要纹饰，四面交接处，则饰以展棱，展棱之上为牛首，下为餐餐", "以饕餮作为主要纹饰，四面交接处，则饰以扉棱，扉棱之上为牛首，下为饕餮"]],
    },
}


def apply_verified_answer_overrides(records: list[dict]) -> list[dict]:
    for rec in records:
        spec = VERIFIED_ANSWER_OVERRIDES.get(rec.get("id"))
        if not spec or rec.get("sourceDocId") != spec["sourceDocId"]:
            continue
        for field in ("question", "answerText", "sourcePage", "sourceLocator"):
            if field in spec:
                rec[field] = spec[field]
        if "sourceRefs" in spec:
            rec["sourceRefs"] = [dict(r) for r in spec["sourceRefs"]]
        for old, new in spec.get("answerReplacements", []):
            if old not in rec["answerText"]:
                raise ValueError(f"verified replacement target missing for {rec['id']}: {old}")
            rec["answerText"] = rec["answerText"].replace(old, new)
    return records
