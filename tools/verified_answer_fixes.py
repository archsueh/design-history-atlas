#!/usr/bin/env python3
"""Verified answer-text / page overrides for specific deduplicated records.

Applied at the end of load_and_dedupe() in build_private_preview.py so that
re-running tools/export_bank_data.py does not resurrect OCR-mangled structures.
Each override is keyed by the stable question id and matched against sourceDocId.
"""

VERIFIED_ANSWER_OVERRIDES = {
    "sq-b324095ba1861f82": {
        "sourceDocId": "e7fdb836c0",
        "answerText": "\n".join([
            "中国古代的家具设计有着非常悠久的历史。历代家具各具特色，并自成体系，且具有强烈的民族风格。",
            "其中，最典型的是古雅精美的明式家具，明式家具以其造型美观、用材考究、制作精美的特色而著称于世。",
            "明式家具的艺术特色主要表现在材质方面的色泽美、纹理美、气味美；造型艺术方面简洁优美的造型与合理功能相结合的特点；在装饰艺术方面的雕刻表现手法等。",
            "（1）材质的艺术性：用材考究是明式家具的一个突出特点。明式家具多选用名贵的木材，这些材质对家具的造型结构和外观具有很大影响。",
            "①色泽美：明式家具的颜色纯净透亮，经过打磨、烫蜡之后，呈现一种赏心悦目的琥珀似的暖色调。",
            "②纹理美：明式家具的选材，不论是纵切纹和横切纹都很活泼、自然。形态千变万化，给人以一种自由、奔放的联想。",
            "③气味美：在木材中一般都含有一些沁人心脾的树脂，给人一种愉快的气氛。",
            "④表面形态之美：木材家具随着时间的推移，不断接受空气的氧化，人手的抚摩等因素而使家具的表面形态呈现一种全新的视觉感受效果。",
            "（2）造型的艺术性",
            "①结构方面：明式家具的设计更讲求严密的比例关系和适宜的尺度，精巧的制造工艺美给人以适用的喜悦。",
            "②明式家具的造型美：简练优美的造型与合理的功能是明式家具的重要特征。造型上特别注重线条的运用。",
            "（3）装饰的艺术性",
            "①结构部件装饰：明式家具的每一部件对家具的整体作用都很科学、合理，既能使家具本身坚固持久，又可获得装饰和美化家具的艺术效果。",
            "②线脚装饰：对家具的某一部件进行的纯装饰手法，对家具的结构并无作用，但线脚在很大程度上增加了家具的优美、柔和之感。",
            "③雕刻装饰：雕刻手法以浮雕最为常用。雕刻题材广泛，刀法线条流畅，生动形象极富生气。",
        ]),
        # Answer text verified against original PDF p.37-p.38 (shaPrefix e7fdb836c0);
        # p.6 is an earlier same-title variant merged during stem dedupe, not this answer.
        "sourcePage": 37,
        "sourceLocator": "PDF p.37；OCR p0037",
        "sourceRefs": [
            {"docId": "e7fdb836c0", "page": 37},
            {"docId": "e7fdb836c0", "page": 38},
        ],
    },
}


def apply_verified_answer_overrides(records: list[dict]) -> list[dict]:
    for rec in records:
        spec = VERIFIED_ANSWER_OVERRIDES.get(rec.get("id"))
        if not spec or rec.get("sourceDocId") != spec["sourceDocId"]:
            continue
        for field in ("answerText", "sourcePage", "sourceLocator"):
            rec[field] = spec[field]
        rec["sourceRefs"] = [dict(r) for r in spec["sourceRefs"]]
    return records
