@metadata @document @ebuttd_conversion 
Feature: Converted EBUTTD file contains required metadata elements

  Scenario Outline: It adds two conformsToStandard elements to the EBU-TT-D metadata
    Given an xml file "complete_document_media.xml"
    When the document is generated
    And the EBU-TT-Live document is denested
    And the EBU-TT-Live document is valid
    And the EBU-TT-Live document is converted to EBU-TT-D
    Then EBUTTD document is valid
    And the EBUTTD document contains a documentMetadata element <element_name> with value <element_value>

    Examples:
      | element_name       | element_value                                |
      | conformsToStandard | http://www.w3.org/ns/ttml/profile/imsc1/text |
      | conformsToStandard | urn:ebu:tt:distribution:2018-04              |
