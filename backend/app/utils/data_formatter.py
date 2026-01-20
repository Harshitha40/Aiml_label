"""
Utility functions for formatting data for display in the application
"""
import json
from typing import Any, Dict, List, Union


def format_extracted_data_as_string(extracted_data: Union[Dict, str, None]) -> str:
    """
    Convert extracted data (JSON format) to a readable string format for display
    
    Args:
        extracted_data: The extracted data from cleaned text (can be dict, JSON string, or None)
        
    Returns:
        Formatted string representation of the extracted data
    """
    if not extracted_data:
        return "No extracted data available"
    
    # If it's a string, try to parse it as JSON
    if isinstance(extracted_data, str):
        try:
            extracted_data = json.loads(extracted_data)
        except json.JSONDecodeError:
            # If it's not valid JSON, return as is
            return extracted_data
    
    # If it's not a dict at this point, convert to string
    if not isinstance(extracted_data, dict):
        return str(extracted_data)
    
    # Format the dictionary into a readable string
    formatted_lines = []
    formatted_lines.append("=== EXTRACTED MEDICAL DATA ===\n")
    
    # Patient Information
    if any(key in extracted_data for key in ['patient_name', 'age', 'gender']):
        formatted_lines.append("PATIENT INFORMATION:")
        if extracted_data.get('patient_name'):
            formatted_lines.append(f"  Name: {extracted_data['patient_name']}")
        if extracted_data.get('age'):
            formatted_lines.append(f"  Age: {extracted_data['age']}")
        if extracted_data.get('gender'):
            formatted_lines.append(f"  Gender: {extracted_data['gender']}")
        formatted_lines.append("")
    
    # Visit Information
    if extracted_data.get('date_of_visit'):
        formatted_lines.append("VISIT INFORMATION:")
        formatted_lines.append(f"  Date: {extracted_data['date_of_visit']}")
        formatted_lines.append("")
    
    # Symptoms
    if extracted_data.get('symptoms'):
        formatted_lines.append("SYMPTOMS:")
        symptoms = extracted_data['symptoms']
        if isinstance(symptoms, list):
            for symptom in symptoms:
                formatted_lines.append(f"  • {symptom}")
        else:
            formatted_lines.append(f"  {symptoms}")
        formatted_lines.append("")
    
    # Diagnosis
    if extracted_data.get('diagnosis'):
        formatted_lines.append("DIAGNOSIS:")
        formatted_lines.append(f"  {extracted_data['diagnosis']}")
        formatted_lines.append("")
    
    # Medications
    if extracted_data.get('medications'):
        formatted_lines.append("MEDICATIONS:")
        medications = extracted_data['medications']
        if isinstance(medications, list):
            for med in medications:
                formatted_lines.append(f"  • {med}")
        else:
            formatted_lines.append(f"  {medications}")
        formatted_lines.append("")
    
    # Test Results
    if extracted_data.get('test_results'):
        formatted_lines.append("TEST RESULTS:")
        test_results = extracted_data['test_results']
        if isinstance(test_results, list):
            for test in test_results:
                formatted_lines.append(f"  • {test}")
        else:
            formatted_lines.append(f"  {test_results}")
        formatted_lines.append("")
    
    # Vital Signs
    if extracted_data.get('vital_signs'):
        formatted_lines.append("VITAL SIGNS:")
        vital_signs = extracted_data['vital_signs']
        if isinstance(vital_signs, dict):
            for key, value in vital_signs.items():
                formatted_lines.append(f"  {key.replace('_', ' ').title()}: {value}")
        else:
            formatted_lines.append(f"  {vital_signs}")
        formatted_lines.append("")
    
    # Doctor's Notes
    if extracted_data.get('doctor_notes'):
        formatted_lines.append("DOCTOR'S NOTES:")
        formatted_lines.append(f"  {extracted_data['doctor_notes']}")
        formatted_lines.append("")
    
    # Any other fields not covered above
    standard_fields = {
        'patient_name', 'age', 'gender', 'date_of_visit', 'symptoms',
        'diagnosis', 'medications', 'test_results', 'vital_signs', 'doctor_notes'
    }
    
    other_fields = {k: v for k, v in extracted_data.items() if k not in standard_fields and v}
    if other_fields:
        formatted_lines.append("ADDITIONAL INFORMATION:")
        for key, value in other_fields.items():
            field_name = key.replace('_', ' ').title()
            if isinstance(value, (list, dict)):
                formatted_lines.append(f"  {field_name}:")
                formatted_lines.append(f"    {json.dumps(value, indent=4)}")
            else:
                formatted_lines.append(f"  {field_name}: {value}")
        formatted_lines.append("")
    
    return "\n".join(formatted_lines)


def format_extracted_data_as_html(extracted_data: Union[Dict, str, None]) -> str:
    """
    Convert extracted data to HTML format for rich display
    
    Args:
        extracted_data: The extracted data from cleaned text
        
    Returns:
        HTML formatted string
    """
    if not extracted_data:
        return "<p><em>No extracted data available</em></p>"
    
    # If it's a string, try to parse it as JSON
    if isinstance(extracted_data, str):
        try:
            extracted_data = json.loads(extracted_data)
        except json.JSONDecodeError:
            return f"<pre>{extracted_data}</pre>"
    
    if not isinstance(extracted_data, dict):
        return f"<pre>{str(extracted_data)}</pre>"
    
    html_parts = []
    html_parts.append('<div class="extracted-data">')
    html_parts.append('<h3>Extracted Medical Data</h3>')
    
    # Patient Information
    if any(key in extracted_data for key in ['patient_name', 'age', 'gender']):
        html_parts.append('<div class="section">')
        html_parts.append('<h4>Patient Information</h4>')
        html_parts.append('<ul>')
        if extracted_data.get('patient_name'):
            html_parts.append(f'<li><strong>Name:</strong> {extracted_data["patient_name"]}</li>')
        if extracted_data.get('age'):
            html_parts.append(f'<li><strong>Age:</strong> {extracted_data["age"]}</li>')
        if extracted_data.get('gender'):
            html_parts.append(f'<li><strong>Gender:</strong> {extracted_data["gender"]}</li>')
        html_parts.append('</ul>')
        html_parts.append('</div>')
    
    # Symptoms
    if extracted_data.get('symptoms'):
        html_parts.append('<div class="section">')
        html_parts.append('<h4>Symptoms</h4>')
        html_parts.append('<ul>')
        symptoms = extracted_data['symptoms']
        if isinstance(symptoms, list):
            for symptom in symptoms:
                html_parts.append(f'<li>{symptom}</li>')
        else:
            html_parts.append(f'<li>{symptoms}</li>')
        html_parts.append('</ul>')
        html_parts.append('</div>')
    
    # Diagnosis
    if extracted_data.get('diagnosis'):
        html_parts.append('<div class="section">')
        html_parts.append('<h4>Diagnosis</h4>')
        html_parts.append(f'<p>{extracted_data["diagnosis"]}</p>')
        html_parts.append('</div>')
    
    # Medications
    if extracted_data.get('medications'):
        html_parts.append('<div class="section">')
        html_parts.append('<h4>Medications</h4>')
        html_parts.append('<ul>')
        medications = extracted_data['medications']
        if isinstance(medications, list):
            for med in medications:
                html_parts.append(f'<li>{med}</li>')
        else:
            html_parts.append(f'<li>{medications}</li>')
        html_parts.append('</ul>')
        html_parts.append('</div>')
    
    html_parts.append('</div>')
    return ''.join(html_parts)
