from pathlib import Path

from emissions import factor_loader


def test_load_epa_factors_reads_official_headers(tmp_path: Path):
    csv_path = tmp_path / "epa.csv"
    csv_path.write_text(
        "\n".join(
            [
                '"2017 NAICS Code","2017 NAICS Title","GHG","Unit","Supply Chain Emission Factors without Margins","Margins of Supply Chain Emission Factors","Supply Chain Emission Factors with Margins","Reference USEEIO Code"',
                '518210,"Data Processing","All GHGs","kg CO2e/2022 USD, purchaser price",0.31,0.10,0.41,"5182A0"',
            ]
        )
    )

    factor_loader.load_epa_factors.cache_clear()
    lookup = factor_loader.load_epa_factors(csv_path)
    assert "518210" in lookup
    assert lookup["518210"].factor_with_margins == 0.41
    assert lookup["518210"].unit == "kg CO2e/2022 USD, purchaser price"
