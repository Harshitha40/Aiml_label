
    def generate_lifestyle_recommendations(self, disease: str, age: int, symptoms: str = None) -> Dict[str, list]:
        """
        Generate personalized diet and exercise recommendations based on patient condition
        
        Args:
            disease: Patient's disease/condition
            age: Patient's age
            symptoms: Optional symptoms list
            
        Returns:
            Dictionary with 'diet' and 'exercises' lists
        """
        try:
            symptoms_text = f"Symptoms: {symptoms}" if symptoms else ""
            
            prompt = f"""You are a medical lifestyle expert.
            
Based on the following patient profile, provide personalized diet and exercise recommendations.

Patient Profile:
- Condition/Disease: {disease}
- Age: {age}
{symptoms_text}

Provide specific, actionable advice.
- Diet: What to eat, what to avoid.
- Exercises: Age-appropriate physical activities.

Return ONLY a valid JSON object with this exact structure:
{{
    "diet": [
        "Concise diet tip 1",
        "Concise diet tip 2",
        "Concise diet tip 3",
        "Concise diet tip 4"
    ],
    "exercises": [
        "Concise exercise tip 1",
        "Concise exercise tip 2",
        "Concise exercise tip 3",
        "Concise exercise tip 4"
    ]
}}
"""
            logger.info(f"Generating lifestyle recommendations for {disease} (Age: {age})")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a medical expert providing personalized lifestyle advice. Return ONLY valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=600
            )
            
            if not response or not response.choices:
                raise ValueError("Empty response from LLM")
            
            result = response.choices[0].message.content.strip()
            
            # Parse JSON
            try:
                # Handle markdown code blocks
                if "```" in result:
                    parts = result.split("```")
                    for part in parts:
                        part = part.strip()
                        if part.startswith("json"):
                            part = part[4:].strip()
                        if part.startswith("{"):
                            result = part
                            break
                            
                data = json.loads(result)
                
                # Validation
                if not isinstance(data, dict):
                    data = {}
                return {
                    "diet": data.get("diet", ["Eat a balanced diet"]),
                    "exercises": data.get("exercises", ["Stay active"])
                }
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse lifestyle JSON: {result}")
                return {
                    "diet": ["Eat a balanced diet rich in vegetables", "Stay hydrated"],
                    "exercises": ["Light walking", "Gentle stretching"]
                }
                
        except Exception as e:
            logger.error(f"Error generating lifestyle recommendations: {str(e)}", exc_info=True)
            return {
                "diet": ["Maintain a healthy balanced diet"],
                "exercises": ["Regular light activity as tolerated"]
            }
