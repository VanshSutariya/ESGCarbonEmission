from inference import candidate_mapper


def test_map_naics_2022_to_2017_direct(monkeypatch):
    monkeypatch.setattr(
        candidate_mapper,
        "get_naics_2022_record",
        lambda code: {"naics_2022_code": code, "naics_2022_title": "Cloud Hosting"},
    )
    monkeypatch.setattr(
        candidate_mapper,
        "get_concordance_candidates",
        lambda code: [
            {
                "naics_2022_code": code,
                "naics_2022_title": "Cloud Hosting",
                "naics_2017_code": "518210",
                "naics_2017_title": "Data Processing",
                "is_ambiguous": "False",
            }
        ],
    )
    result = candidate_mapper.map_naics_2022_to_2017("518210")
    assert result.naics_2017_code == "518210"
    assert result.requires_review is False
    assert result.resolution == "direct"


def test_map_naics_2022_to_2017_ambiguous(monkeypatch):
    monkeypatch.setattr(
        candidate_mapper,
        "get_naics_2022_record",
        lambda code: {"naics_2022_code": code, "naics_2022_title": "Mixed Service"},
    )
    monkeypatch.setattr(
        candidate_mapper,
        "get_concordance_candidates",
        lambda code: [
            {
                "naics_2022_code": code,
                "naics_2022_title": "Mixed Service",
                "naics_2017_code": "541511",
                "naics_2017_title": "Custom Computer Programming Services",
                "is_ambiguous": "True",
            },
            {
                "naics_2022_code": code,
                "naics_2022_title": "Mixed Service",
                "naics_2017_code": "541512",
                "naics_2017_title": "Computer Systems Design Services",
                "is_ambiguous": "True",
            },
        ],
    )
    result = candidate_mapper.map_naics_2022_to_2017("541510")
    assert result.naics_2017_code in {"541511", "541512"}
    assert result.requires_review is True
