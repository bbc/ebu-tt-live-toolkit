Feature: RoleMixin role assignment functionality

    Scenario Outline: If a role inherited properly
        Given an xml file "role_inherited_content.xml"
        When the document is generated
        And the EBU-TT-Live document is valid
        Then the role in <elem_id> is <computed_value>

        Examples:
            | elem_id | computed_value |
            | d1      | caption        |
            | d2      | caption        |
            | p1      | caption, sound |
            | d5      | caption        |

    Scenario Outline: If a role inherited properly with metadata
        Given an xml file "role_inherited_content_metadata.xml"
        When the document is generated
        And the EBU-TT-Live document is valid
        Then the role in <elem_id> is <computed_value>

        Examples:
            | elem_id | computed_value              |
            | d1      | caption, description        |
            | d2      | caption, description        |
            | p1      | caption, sound, description |
            | d5      | caption, description        |
