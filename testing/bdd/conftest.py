import os

import pytest
from jinja2 import Environment, FileSystemLoader
from pytest_bdd import given, parsers, then, when

from ebu_tt_live.bindings._ebuttdt import (
    CellFontSizeType,
    FullClockTimingType,
    LimitedClockTimingType,
    lineHeightType,
)
from ebu_tt_live.bindings.converters.ebutt1_ebutt3 import EBUTT1EBUTT3Converter
from ebu_tt_live.bindings.converters.ebutt3_ebuttd import EBUTT3EBUTTDConverter
from ebu_tt_live.bindings.converters.timedelta_converter import (
    FixedOffsetSMPTEtoTimedeltaConverter,
)
from ebu_tt_live.clocks.local import LocalMachineClock
from ebu_tt_live.clocks.media import MediaClock
from ebu_tt_live.documents import (
    EBUTT3Document,
    EBUTT3DocumentSequence,
    EBUTTDDocument,
)
from ebu_tt_live.documents.ebutt1 import EBUTT1Document
from ebu_tt_live.node.denester import DenesterNode

# Utility functions


def empty_to_none(value):
    """
    A converter that returns None for empty strings, used in legacy_name()
    """
    return None if value.strip() == "" else value


def legacy_name(
        name: str) -> dict:
    """
    Utility function to map a legacy style name with <field> parameters
    into a parsers.re with converters, to be able to handle null values.

    To use, replace the name or parser arg with
    **legacy_name(name="the step <name>") in a step definition.
    There's no need to use this where there are no <field>s.

    Inspired by (but better than!)
    https://pytest-bdd.readthedocs.io/en/latest/#handling-empty-example-cells
    - in older versions of pytest-bdd steps like this were decoded for you,
    but in someone's wisdom that functionality was removed. A key issue with
    its removal was that to handle empty values as None you'd need to have
    two step definitions that were almost the same, and get them in the right
    order. Using this avoids that issue.
    """
    # Gather the variables and
    # convert from "the <x> and the <y>" to
    # parsers.re("the [<]?(?P<{x}>[^<>]*)[>]? and the [<]?(?P<{y}>[^<>]*)[>]?")
    variables: list[str] = []
    start_pos: int = name.find('<') + 1
    while start_pos != 0:
        end_pos = name.find('>', start_pos)
        if end_pos == -1:
            break
        variable = name[start_pos:end_pos]
        variables.append(variable)

        start_pos = name.find('<', end_pos) + 1

    for variable in variables:
        name = name.replace(
            f'<{variable}>',
            f'[<]?(?P<{variable}>[^<>]*)[>]?')

    return {
        "name": parsers.re(name=name),
        "converters": {v: empty_to_none for v in variables}
        }


@given(
    **legacy_name(name='an xml file <xml_file>'),
    target_fixture='template_file')
@given(
    name=parsers.parse(name='an xml file {xml_file}'),
    target_fixture='template_file')
def template_file(xml_file: str):
    xml_file = xml_file.strip('"')
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    j2_env = Environment(
        loader=FileSystemLoader(os.path.join(cur_dir, 'templates')),
        trim_blocks=True)
    return j2_env.get_template(xml_file)


@given(name='it has the following template variables')
@when(name='it has the following template variables')
def template_file_with_variables(datatable, template_dict):
    keys = datatable[0]
    values = [empty_to_none(value=v) for v in datatable[1]]
    # remove keys where the value is None
    for i in range(len(keys)-1, 0, -1):
        if values[i] is None:
            del values[i]
            del keys[i]
    data = dict(zip(keys, values))
    template_dict.update(data)


@given(
    **legacy_name(name='a first xml file <xml_file_1>'),
    target_fixture='template_file_one')
def template_file_one(xml_file_1):
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    j2_env = Environment(
        loader=FileSystemLoader(os.path.join(cur_dir, 'templates')),
        trim_blocks=True)
    return j2_env.get_template(xml_file_1)


@then(
    **legacy_name(name='a second xml file <xml_file_2>'),
    target_fixture='template_file_two')
def template_file_two(xml_file_2):
    cur_dir = os.path.dirname(os.path.abspath(__file__))
    j2_env = Environment(
        loader=FileSystemLoader(os.path.join(cur_dir, 'templates')),
        trim_blocks=True)
    return j2_env.get_template(xml_file_2)


# Calling fixtures directly is deprecated, this solution described at
# https://docs.pytest.org/en/latest/deprecations.html#calling-fixtures-directly
# seems to work, creating a named fixture rather than defining the "then"
# step as a fixture directly.
@pytest.fixture(name='template_file_two')
def template_file_two_fixture(xml_file_2):
    return template_file_two(xml_file_2)

# NOTE: Some of the code below includes handling of SMPTE time base, which was
# removed from version 1.0 of the specification.


@given(
    **legacy_name(
        name='a sequence with the following identifier and timeBase'),
    target_fixture='sequence')
def sequence(datatable):
    keys = datatable[0]
    values = datatable[1]
    data = dict(zip(keys, values))
    sequence_identifier = data['sequence_identifier']
    time_base = data['time_base']
    ref_clock = None
    if time_base == 'clock':
        ref_clock = LocalMachineClock()
    elif time_base == 'media':
        ref_clock = MediaClock()
    elif time_base == 'smpte':
        raise NotImplementedError()
    sequence = EBUTT3DocumentSequence(
        sequence_identifier,
        ref_clock,
        'en-GB',
        verbose=True)
    return sequence


@then('document is valid')
def valid_doc(template_file, template_dict):
    xml_file = template_file.render(template_dict)
    # print(f"xml_file: \n{xml_file}")
    document = EBUTT3Document.create_from_xml(xml_file)
    assert isinstance(document, EBUTT3Document)


@then('the first document is valid')
def valid_first_doc(template_file_one, template_dict):
    xml_file_1 = template_file_one.render(template_dict)
    # print(f"xml_file_1: \n{xml_file_1}")
    document = EBUTT3Document.create_from_xml(xml_file_1)
    assert isinstance(document, EBUTT3Document)


@then('the second document is valid')
def valid_second_doc(template_file_two, template_dict):
    xml_file_2 = template_file_two.render(template_dict)
    document = EBUTT3Document.create_from_xml(xml_file_2)
    assert isinstance(document, EBUTT3Document)


@then('document is invalid')
def invalid_doc(template_file, template_dict):
    xml_file = template_file.render(template_dict)
    # print(f"xml_file: \n{xml_file}")
    with pytest.raises(Exception):  # noqa: B017
        EBUTT3Document.create_from_xml(xml_file)


@given('the document is generated', target_fixture='gen_document')
def gen_document(template_file, template_dict):
    # TODO: This is legacy and to be removed when tests are refactored
    # print('the document is generated')
    # print('template dict: {}'.format(template_dict))
    xml_file = template_file.render(template_dict)
    # print('xml_file:')
    # print(xml_file)
    document = EBUTT3Document.create_from_xml(xml_file)
    document.validate()
    return document


@when('the document is generated')
def when_doc_generated(test_context, template_dict, template_file):
    # This is a more standard-compliant way to do this
    # print('when the document is generated')
    # print('template dict: {}'.format(template_dict))
    xml_file = template_file.render(template_dict)
    # print('xml_file:')
    # print(xml_file)
    document = EBUTT3Document.create_from_xml(
        xml_file,
        availability_time=test_context.get('availability_time'))
    test_context['document'] = document


@given('the first document is generated', target_fixture='gen_first_document')
def gen_first_document(test_context, template_dict, template_file_one):
    xml_file_1 = template_file_one.render(template_dict)
    document1 = EBUTT3Document.create_from_xml(xml_file_1)
    test_context['document1'] = document1
    document1.validate()
    return document1


@then('the second document is generated', target_fixture='gen_second_document')
def gen_second_document(test_context, template_dict, template_file_two):
    xml_file_2 = template_file_two.render(template_dict)
    document2 = EBUTT3Document.create_from_xml(xml_file_2)
    test_context['document2'] = document2
    document2.validate()
    return document2


@when('the EBU-TT-Live document is denested')
def denest_ebutt3_document(test_context):
    print('denester input')
    print(test_context["document"].get_xml())
    test_context["document"] = DenesterNode.denest(test_context["document"])
    print('denester output')
    print(test_context["document"].get_xml())


@then('the EBU-TT-Live document is valid')
def then_ebutt3_document_valid(test_context):
    ebutt3_document = test_context['document']
    ebutt3_document.validate()
    print('valid EBU-TT-Live document:')
    print(ebutt3_document.get_xml())
    assert isinstance(ebutt3_document, EBUTT3Document)


@when('the EBU-TT-Live document is valid')
def when_ebutt3_document_valid(test_context):
    ebutt3_document = test_context['document']
    ebutt3_document.validate()
    print('valid EBU-TT-Live document:')
    print(ebutt3_document.get_xml())
    assert isinstance(ebutt3_document, EBUTT3Document)


@when('the EBU-TT-Live document is converted to EBU-TT-D')
def convert_to_ebuttd(test_context):
    ebuttd_converter = EBUTT3EBUTTDConverter(None)
    doc_xml = test_context["document"].get_xml()
    print('convert to EBU-TT-D. Incoming doc:')
    print(doc_xml)
    ebutt3_doc = test_context["document"]
    converted_bindings = ebuttd_converter.convert_document(ebutt3_doc.binding)
    ebuttd_document = EBUTTDDocument.create_from_raw_binding(
        converted_bindings)
    test_context['ebuttd_document'] = ebuttd_document


# Calling fixtures directly is deprecated, this solution described at
# https://docs.pytest.org/en/latest/deprecations.html#calling-fixtures-directly
# seems to work, creating a named fixture rather than defining the "then"
# step as a fixture directly.
@pytest.fixture(name='gen_second_document')
def gen_second_document_fixture(
        test_context,
        template_dict,
        template_file_two):
    return gen_second_document(test_context, template_dict, template_file_two)


@then('EBUTTD document is valid')
def then_ebuttd_document_valid(test_context):
    ebuttd_document = test_context['ebuttd_document']
    # print('EBU-TT-D document before validation:')
    # print(ebuttd_document.get_xml().decode('utf-8'))
    ebuttd_document.validate()
    # print('valid EBU-TT-D document:')
    # print(ebuttd_document.get_xml().decode('utf-8'))
    assert isinstance(ebuttd_document, EBUTTDDocument)


@when('the XML is parsed as a valid EBU-TT-1 document')
def when_document_parsed_ebutt1(test_context, template_file, template_dict):
    xml_text = template_file.render(template_dict)
    ebutt1_document = EBUTT1Document.create_from_xml(xml_text)
    ebutt1_document.validate()
    test_context['ebutt1_document'] = ebutt1_document


@when(
    'the EBU-TT-1 converter is set to use the documentIdentifier as a '
    'sequenceIdentifier')
def when_converter_uses_docId_as_seqId(test_context):
    test_context['use_doc_id_as_seq_id'] = True


@when(
    'the EBU-TT-1 converter is set not to use the documentIdentifier as a '
    'sequenceIdentifier')
def when_converter_does_not_use_docId_as_seqId(test_context):
    test_context['use_doc_id_as_seq_id'] = False


@when('the EBU-TT-1 converter is set to use a FixedOffsetSMPTEConverter')
def when_converter_set_to_use_fixed_offset_smpte_converter(test_context):
    document = test_context['ebutt1_document'].binding
    if document.timeBase == 'smpte':
        start_of_programme = '00:00:00:00'
        head_metadata = document.head.metadata
        if head_metadata:
            doc_metadata = head_metadata.documentMetadata
            if doc_metadata and doc_metadata.documentStartOfProgramme:
                start_of_programme = doc_metadata.documentStartOfProgramme
        print(
            f'making a FixedOffsetTimedeltaConverter for start_of_programme '
            f'{start_of_programme}')
        test_context['smpte_to_timedelta_converter'] = \
            FixedOffsetSMPTEtoTimedeltaConverter(
                start_of_programme,
                document.frameRate,
                document.frameRateMultiplier,
                document.dropMode
            )
    else:
        print(
            'tried making a FixedOffsetSMPTEConvverter but document timebase '
            'was not SMPTE')
        assert(False)


@when(**legacy_name(name='the document\'s timeBase is set to <timebase>'))
def when_document_timebase(template_dict, timebase):
    # timeBase in ebutt1_template.xml is 'media' by default
    template_dict['timeBase'] = timebase


@when('the EBU-TT-1 document is converted to EBU-TT-Live')
def when_ebutt1_converted_to_ebutt3(test_context):
    use_doc_id_as_seq_id = test_context.get('use_doc_id_as_seq_id', False)
    seq_id = test_context.get('converter_seq_id', 'TestConverter')
    time_converter = test_context.get('smpte_to_timedelta_converter')
    ebutt1_converter = EBUTT1EBUTT3Converter(
        sequence_id=seq_id,
        use_doc_id_as_seq_id=use_doc_id_as_seq_id)
    doc_xml = test_context["ebutt1_document"].get_xml()
    ebutt1_doc = EBUTT1Document.create_from_xml(doc_xml)
    converted_bindings = ebutt1_converter.convert_document(
        ebutt1_doc.binding,
        smpte_to_timedelta_converter=time_converter)
    ebutt3_document = EBUTT3Document.create_from_raw_binding(
        converted_bindings)
    test_context['document'] = ebutt3_document


def timestr_to_timedelta(time_str, time_base):
    # print(f"timestr_to_timedelta time_str={time_str} time_base={time_base}")
    if time_base == 'clock':
        return LimitedClockTimingType(time_str).timedelta
    elif time_base == 'media':
        return FullClockTimingType(time_str).timedelta
    elif time_base == 'smpte':
        raise NotImplementedError('SMPTE needs implementation')


@then(**legacy_name(name='it has computed begin time <computed_begin>'))
def valid_computed_begin_time(computed_begin, gen_document):
    computed_begin_timedelta = timestr_to_timedelta(
        computed_begin,
        gen_document.time_base)
    assert gen_document.computed_begin_time == computed_begin_timedelta


@when(**legacy_name('it has body begin time <body_begin>'))
def when_body_begin(body_begin, template_dict):
    template_dict['body_begin'] = body_begin


@when(**legacy_name('it has body duration <body_dur>'))
def when_body_dur(body_dur, template_dict):
    template_dict['body_dur'] = body_dur


@when(**legacy_name('it has body end time <body_end>'))
def when_body_end(body_end, template_dict):
    template_dict['body_end'] = body_end


@when(**legacy_name('it has div begin time <div_begin>'))
def when_div_begin(div_begin, template_dict):
    template_dict['div_begin'] = div_begin


@when(**legacy_name('it has div end time <div_end>'))
def when_div_end(div_end, template_dict):
    template_dict['div_end'] = div_end


@when(**legacy_name('it has p begin time <p_begin>'))
def when_p_begin(p_begin, template_dict):
    template_dict['p_begin'] = p_begin


@when(**legacy_name('it has p end time <p_end>'))
def when_p_end(p_end, template_dict):
    template_dict['p_end'] = p_end


@when(**legacy_name('it has p1 begin time <p1_begin>'))
def when_p1_begin(p1_begin, template_dict):
    template_dict['p1_begin'] = p1_begin


@when(**legacy_name('it has p1 end time <p1_end>'))
def when_p1_end(p1_end, template_dict):
    template_dict['p1_end'] = p1_end


@when(**legacy_name('it has span1 begin time <span1_begin>'))
def when_span1_begin(span1_begin, template_dict):
    template_dict['span1_begin'] = span1_begin


@when(**legacy_name('it has nestedSpan begin time <nestedSpan_begin>'))
def when_nestedSpan_begin(nestedSpan_begin, template_dict):
    template_dict['nestedSpan_begin'] = nestedSpan_begin


@when(**legacy_name('it has nestedSpan end time <nestedSpan_end>'))
def when_nestedSpan_end(nestedSpan_end, template_dict):
    template_dict['nestedSpan_end'] = nestedSpan_end


@when(**legacy_name('it has span1 end time <span1_end>'))
def when_span1_end(span1_end, template_dict):
    template_dict['span1_end'] = span1_end


@when(**legacy_name('it has br <br>'))
def when_br(br, template_dict):
    template_dict['br'] = br


@when(**legacy_name('it has span2 begin time <span2_begin>'))
def when_span2_begin(span2_begin, template_dict):
    template_dict['span2_begin'] = span2_begin


@when(**legacy_name('it has span2 end time <span2_end>'))
def when_span2_end(span2_end, template_dict):
    template_dict['span2_end'] = span2_end


@when(**legacy_name('it has span3 begin time <span3_begin>'))
def when_span3_begin(span3_begin, template_dict):
    template_dict['span3_begin'] = span3_begin


@when(**legacy_name('it has span3 end time <span3_end>'))
def when_span3_end(span3_end, template_dict):
    template_dict['span3_end'] = span3_end


@when(**legacy_name('it has div_region <div_region>'))
def when_div_region(div_region, template_dict):
    template_dict['div_region'] = div_region


@when(**legacy_name('it has p1_region <p1_region>'))
def when_p1_region(p1_region, template_dict):
    template_dict['p1_region'] = p1_region


@when(**legacy_name('it has p2_region <p2_region>'))
def when_p2_region(p2_region, template_dict):
    template_dict['p2_region'] = p2_region


@then(**legacy_name(name='it has computed end time <computed_end>'))
def valid_computed_end_time(computed_end, gen_document):
    if computed_end:
        computed_end_timedelta = timestr_to_timedelta(
            computed_end,
            gen_document.time_base)
    else:
        computed_end_timedelta = None
    assert gen_document.computed_end_time == computed_end_timedelta


# @then(parsers.parse('it has computed end time '))
# def valid_indefinite_computed_end_time(gen_document):
#     required_end_timedelta = None
#     assert gen_document.computed_end_time == required_end_timedelta


computed_style_attribute_casting = {
    'tts:fontSize': CellFontSizeType,
    'tts:direction': str,  # String is good enough PyXB is smart and figures
                           # out the types for us
    'tts:color': str,
    'tts:fontFamily': str,
    'tts:fontStyle': str,
    'tts:fontWeight': str,
    'ebutts:linePadding': str,
    'ebutts:multiRowAlign': str,
    'tts:textAlign': str,
    'tts:textDecoration': str,
    'tts:wrapOption': str,
    'tts:backgroundColor': str,
    'tts:padding': str,
    'tts:unicodeBidi': str,
    'tts:lineHeight': lineHeightType.Factory
}


@then(**legacy_name(
    name='the computed <style_attribute> in <elem_id> is <computed_value>'))
def then_computed_style_value_is(
        style_attribute, elem_id, computed_value, test_context):
    document = test_context['document']
    elem = document.get_element_by_id(elem_id)
    if computed_value:
        assert elem.computed_style.get_attribute_value(style_attribute) == \
            computed_style_attribute_casting[style_attribute](computed_value)
    else:
        assert elem.computed_style.get_attribute_value(style_attribute) is None


@given(
    **legacy_name(name='it has availability time <avail_time>'),
    target_fixture='given_avail_time')
def given_avail_time(avail_time, template_dict, gen_document):
    gen_document.availability_time = timestr_to_timedelta(
        avail_time,
        gen_document.time_base)


@pytest.fixture
def template_dict():
    return {}


@pytest.fixture
def test_context():
    return {}
