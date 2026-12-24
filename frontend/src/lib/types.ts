export type Role = "admin" | "user" | "radiologist";

export interface User {
  id: number;
  email: string;
  full_name: string;
  phone: string | null;
  role: Role;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_at: string;
  user: User;
}

export interface Probability {
  class_index: number;
  class_label: string;
  probability: number;
}

export interface Explanation {
  id: number;
  method: string;
  target_class: number;
  target_layer: string | null;
  heatmap_url: string | null;
  overlay_url: string | null;
}

export interface ModelVersion {
  id: number;
  name: string;
  version: string;
  architecture: string | null;
  is_stub: boolean;
  evaluation_metrics: string | null;
}

export interface Review {
  id: number;
  prediction_id: number;
  reviewer_id: number;
  reviewer_name: string;
  image_quality: "acceptable" | "poor" | "ungradable";
  agrees_with_ai: boolean | null;
  final_class: number | null;
  final_label: string | null;
  notes: string | null;
  reviewed_at: string;
}

export interface PredictionSummary {
  id: number;
  status: string;
  predicted_class: number | null;
  predicted_label: string | null;
  confidence: number | null;
  created_at: string;
  image_filename: string;
  is_stub: boolean;
  reviewed: boolean;
  user_id: number;
  user_email: string | null;
}

export interface PredictionDetail extends PredictionSummary {
  inference_ms: number | null;
  image: {
    id: number;
    original_filename: string;
    content_type: string;
    size_bytes: number;
    width: number;
    height: number;
    uploaded_at: string;
    url: string;
  };
  probabilities: Probability[];
  explanations: Explanation[];
  model_version: ModelVersion | null;
  reviews: Review[];
  disclaimer: string;
}

export interface AdminStats {
  total_users: number;
  active_users: number;
  users_by_role: Record<Role, number>;
  total_predictions: number;
  predictions_last_7_days: number;
  predictions_by_class: Record<string, number>;
  reviewed_predictions: number;
  pending_reviews: number;
}

export const DR_CLASSES = [
  "No Diabetic Retinopathy",
  "Mild Diabetic Retinopathy",
  "Moderate Diabetic Retinopathy",
  "Severe Diabetic Retinopathy",
  "Proliferative Diabetic Retinopathy",
];
