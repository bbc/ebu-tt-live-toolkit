from pytest_bdd import scenarios, then

from testing.bdd.conftest import legacy_name

scenarios('features/metadata/rolemixin_feature.feature')


@then(**legacy_name(name='the role in <elem_id> is <computed_value>'))
def then_computed_style_value_is(elem_id, computed_value, test_context):
    document = test_context['document']
    elem = document.get_element_by_id(elem_id)
    if computed_value == '':
        assert elem.computed_roles == set()
    else:
        expected_roles = {cv.strip() for cv in computed_value.split(",")}
        assert elem.computed_roles == expected_roles
