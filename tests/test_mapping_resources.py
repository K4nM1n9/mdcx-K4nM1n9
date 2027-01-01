from lxml import etree

from mdcx.config.resources import resources


def test_get_info_data_matches_output_language_attrs(monkeypatch):
    xml_info = etree.fromstring(
        """
        <info>
          <a zh_cn="苗条" zh_tw="苗條" jp="スレンダー" keyword=",纖細,苗条的,苗條的," />
        </info>
        """.encode()
    )
    monkeypatch.setattr(resources, "info_mapping_data", xml_info)

    info_data = resources.get_info_data("スレンダー")

    assert info_data["has_name"] is True
    assert info_data["zh_cn"] == "苗条"
    assert info_data["zh_tw"] == "苗條"
    assert info_data["jp"] == "スレンダー"


def test_get_info_data_keeps_keyword_matching(monkeypatch):
    xml_info = etree.fromstring(
        """
        <info>
          <a zh_cn="足交" zh_tw="足交" jp="足交" keyword=",足コキ,足交," />
        </info>
        """.encode()
    )
    monkeypatch.setattr(resources, "info_mapping_data", xml_info)

    info_data = resources.get_info_data("足コキ")

    assert info_data["has_name"] is True
    assert info_data["zh_cn"] == "足交"


def test_get_actor_data_rebuilds_index_when_mapping_table_changes(monkeypatch):
    first = etree.fromstring('<html><a jp="甲" zh_cn="演员甲" keyword=",alice,"/></html>')
    monkeypatch.setattr(resources, "actor_mapping_data", first)
    assert resources.get_actor_data("ALICE")["zh_cn"] == "演员甲"

    # Replacing the table or appending to it must not reuse entries from the old index.
    second = etree.fromstring('<html><a jp="乙" zh_cn="演员乙" keyword=",bob,"/></html>')
    monkeypatch.setattr(resources, "actor_mapping_data", second)
    assert resources.get_actor_data("BOB")["zh_cn"] == "演员乙"
    assert resources.get_actor_data("ALICE")["has_name"] is False

    second.append(etree.fromstring('<a jp="丙" zh_cn="演员丙" keyword=",carol,"/>'))
    assert resources.get_actor_data("CAROL")["zh_cn"] == "演员丙"
