// Copyright BrawlArena. All Rights Reserved.

#include "BAHealthBarWidget.h"

void UBAHealthBarWidget::SetHealthValues(float NewHealth, float NewMaxHealth)
{
	MaxHealth = FMath::Max(NewMaxHealth, 1.0f);
	Health = FMath::Clamp(NewHealth, 0.0f, MaxHealth);
}

float UBAHealthBarWidget::GetHealthPercent() const
{
	return MaxHealth > 0.0f ? Health / MaxHealth : 0.0f;
}
