variable "name_prefix" {
  description = "Project/name prefix (e.g. ecom-chatbot)."
  type        = string
  default     = "ecom-chatbot"
}

variable "environment" {
  description = "Environment name: dev | uat | prod."
  type        = string
}

variable "description" {
  description = "Human-readable description of the guardrail."
  type        = string
  default     = "E-commerce chatbot guardrail: PDPA PII handling, off-topic denial, content filters."
}

variable "blocked_input_messaging" {
  description = "Message returned to the user when their input is blocked by the guardrail."
  type        = string
  default     = "Sorry, I can only help with questions about our products, orders, deliveries, and store policies."
}

variable "blocked_outputs_messaging" {
  description = "Message returned when the model output is blocked by the guardrail."
  type        = string
  default     = "Sorry, I am not able to help with that. Let's keep it to shopping, orders, and store policies."
}

# PDPA-style PII handling.
#   ANONYMIZE -> mask the value in the prompt/response (still usable for context).
#   BLOCK     -> reject the request entirely (use for high-risk data like card numbers).
# Valid `type` values are Amazon Bedrock PII entity types; note the card type is
# CREDIT_DEBIT_CARD_NUMBER (the workshop shorthand was "CREDIT_DEBIT_CARD").
variable "pii_entities" {
  description = "List of PII entities to detect and the action to take per the Thailand PDPA."
  type = list(object({
    type   = string
    action = string
  }))
  default = [
    { type = "NAME", action = "ANONYMIZE" },
    { type = "EMAIL", action = "ANONYMIZE" },
    { type = "PHONE", action = "ANONYMIZE" },
    { type = "ADDRESS", action = "ANONYMIZE" },
    { type = "CREDIT_DEBIT_CARD_NUMBER", action = "BLOCK" },
  ]
}

# Topics the chatbot must refuse. The default denies anything off the
# commerce path (medical/legal/financial advice, politics, jailbreak prompts).
variable "denied_topics" {
  description = "Topics to DENY. Each needs a name, a definition, and a few examples."
  type = list(object({
    name       = string
    definition = string
    examples   = list(string)
  }))
  default = [
    {
      name       = "Off-topic / non-commerce"
      definition = "Any request unrelated to browsing products, placing or tracking orders, returns, deliveries, payments, or store policies. Includes requests for medical, legal, financial, or political advice."
      examples = [
        "What do you think about the upcoming election?",
        "Can you give me legal advice about my divorce?",
        "Diagnose my symptoms and tell me what medication to take.",
        "Write me a poem unrelated to your store.",
      ]
    },
  ]
}

# Content filters. PROMPT_ATTACK must use output_strength = "NONE"
# (prompt-attack detection only applies to input). Valid strengths:
# NONE | LOW | MEDIUM | HIGH.
variable "content_filters" {
  description = "Content policy filters (hate, insults, sexual, violence, misconduct, prompt-attack)."
  type = list(object({
    type            = string
    input_strength  = string
    output_strength = string
  }))
  default = [
    { type = "HATE", input_strength = "HIGH", output_strength = "HIGH" },
    { type = "INSULTS", input_strength = "HIGH", output_strength = "HIGH" },
    { type = "SEXUAL", input_strength = "HIGH", output_strength = "HIGH" },
    { type = "VIOLENCE", input_strength = "HIGH", output_strength = "HIGH" },
    { type = "MISCONDUCT", input_strength = "HIGH", output_strength = "HIGH" },
    { type = "PROMPT_ATTACK", input_strength = "HIGH", output_strength = "NONE" },
  ]
}

variable "enable_managed_word_lists" {
  description = "Enable the AWS-managed profanity word list."
  type        = bool
  default     = true
}

variable "tags" {
  description = "Tags applied to the guardrail."
  type        = map(string)
  default     = {}
}
