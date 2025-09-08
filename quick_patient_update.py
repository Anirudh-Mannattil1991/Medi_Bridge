#!/usr/bin/env python3
import boto3
from src.database_manager import DatabaseManager

# Quick script to update patient data with age and gender
def update_patient_data():
    db_manager = DatabaseManager()
    
    # Patient updates with age and gender
    patients_data = [
        {
            "patient_id": "patient-001",
            "clinic_id": "clinic-001", 
            "first_name": "John",
            "last_name": "Doe",
            "age": 42,
            "gender": "Male"
        },
        {
            "patient_id": "patient-002", 
            "clinic_id": "clinic-002",
            "first_name": "Jane",
            "last_name": "Smith", 
            "age": 28,
            "gender": "Female"
        },
        {
            "patient_id": "patient-003",
            "clinic_id": "clinic-003",
            "first_name": "Alice", 
            "last_name": "Ng",
            "age": 55,
            "gender": "Female"
        },
        {
            "patient_id": "patient-004",
            "clinic_id": "clinic-004",
            "first_name": "Mohammed",
            "last_name": "Ali",
            "age": 34, 
            "gender": "Male"
        }
    ]
    
    # Update each patient
    for patient in patients_data:
        try:
            # Get existing patient data using correct method
            existing = db_manager.get_patient_by_id(patient["patient_id"], patient["clinic_id"])
            if existing:
                # Update the existing record with age and gender
                existing.update({
                    "age": patient["age"],
                    "gender": patient["gender"],
                    "first_name": patient["first_name"], 
                    "last_name": patient["last_name"]
                })
                
                # Save back to database using direct DynamoDB access
                import boto3
                from typing import Any
                dynamodb: Any = boto3.resource("dynamodb", region_name="us-east-1")
                patients_table = dynamodb.Table("healthcare-patients")
                patients_table.put_item(Item=existing)
                print(f"✅ Updated {patient['first_name']} {patient['last_name']} - Age: {patient['age']}, Gender: {patient['gender']}")
            else:
                print(f"❌ Patient {patient['patient_id']} not found")
        except Exception as e:
            print(f"❌ Error updating {patient['patient_id']}: {e}")

if __name__ == "__main__":
    print("Updating patient data with age and gender...")
    update_patient_data()
    print("✅ Patient data update complete!")
