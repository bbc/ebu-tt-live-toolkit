import xml.etree.ElementTree as ET

from pytest_bdd import scenarios, then

from testing.bdd.conftest import legacy_name

scenarios('features/metadata/ebuttd_required_metadata.feature')


@then(**legacy_name(
    name='the EBUTTD document contains a documentMetadata element '
         '<element_name> with value <element_value>'))
def then_ebuttd_metadata_contains(test_context, element_name, element_value):
    document = test_context['ebuttd_document']
    tree = ET.fromstring(document.get_xml())
    elements = tree.findall(
        path=f'{{http://www.w3.org/ns/ttml}}head/{{http://www.w3.org/ns/ttml}}'
             f'metadata//{{urn:ebu:tt:metadata}}{element_name}')
    assert element_value in [e.text for e in elements]
