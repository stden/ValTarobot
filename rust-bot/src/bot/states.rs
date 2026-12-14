use serde::{Deserialize, Serialize};

#[derive(Clone, Default, Debug, Serialize, Deserialize)]
pub enum OnboardingState {
    #[default]
    Start,
    AskingName,
    AskingGender {
        name: String,
    },
    Completed,
}

#[derive(Clone, Default, Debug, Serialize, Deserialize)]
pub enum BotState {
    #[default]
    Idle,
    Onboarding(OnboardingState),
    ChoosingLayout,
}
