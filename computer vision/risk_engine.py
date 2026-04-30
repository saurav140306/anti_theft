import config


class RiskEngine:
    def calculate_risk(self, detection):
        score = 0
        reasons = []

        hands_detected = detection["hands_detected"]
        num_hands = detection["num_hands"]
        hand_in_zone = detection["hand_in_zone"]
        hand_near_zone = detection["hand_near_zone"]
        rapid_motion = detection["rapid_motion"]

        fallback_detected = detection["fallback_detected"]
        fallback_overlaps_zone = detection["fallback_overlaps_zone"]
        fallback_center_in_zone = detection["fallback_center_in_zone"]

        if not hands_detected and not fallback_detected:
            return {
                "state": "SAFE",
                "score": 0,
                "reason": "No hand detected",
            }

        if hand_in_zone:
            score += config.HAND_IN_ZONE_SCORE
            reasons.append("Hand entered protected zone")

        elif hand_near_zone:
            score += config.HAND_NEAR_ZONE_SCORE
            reasons.append("Hand near protected zone")

        elif hands_detected:
            reasons.append("MediaPipe hand detected away from protected zone")

        if fallback_detected:
            score += config.FALLBACK_DETECTION_SCORE
            reasons.append("Fallback green-box detection active")

        if fallback_overlaps_zone:
            score += config.FALLBACK_ZONE_SCORE
            reasons.append("Fallback box overlaps protected zone")

        # BUG FIX: was incorrectly using HAND_IN_ZONE_SCORE here,
        # which allowed fallback detection to trigger ALARM state.
        # Fallback is visual only — score contribution must be 0.
        if fallback_center_in_zone:
            score += config.FALLBACK_ZONE_SCORE
            reasons.append("Fallback box center inside protected zone")

        if rapid_motion:
            score += config.RAPID_HAND_MOTION_SCORE
            reasons.append("Rapid hand movement detected")

        if num_hands >= 2:
            score += config.MULTIPLE_HANDS_SCORE
            reasons.append("Multiple hands detected")

        if score >= config.ALARM_SCORE_THRESHOLD:
            state = "ALARM"
        elif score >= config.SUSPICIOUS_SCORE_THRESHOLD:
            state = "SUSPICIOUS"
        elif score >= config.WARNING_SCORE_THRESHOLD:
            state = "WARNING"
        else:
            state = "SAFE"

        if not reasons:
            reasons.append("Low-risk hand activity")

        return {
            "state": state,
            "score": score,
            "reason": ", ".join(reasons),
        }