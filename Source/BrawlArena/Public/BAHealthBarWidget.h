// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "BAHealthBarWidget.generated.h"

/**
 * Native parent for health bar widgets.
 *
 * The Blueprint owns presentation; C++ exposes simple values for character code
 * or future GAS delegates to update.
 */
UCLASS(Abstract, Blueprintable)
class BRAWLARENA_API UBAHealthBarWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category="BA|Health")
	void SetHealthValues(float NewHealth, float NewMaxHealth);

	UFUNCTION(BlueprintPure, Category="BA|Health")
	float GetHealth() const { return Health; }

	UFUNCTION(BlueprintPure, Category="BA|Health")
	float GetMaxHealth() const { return MaxHealth; }

	UFUNCTION(BlueprintPure, Category="BA|Health")
	float GetHealthPercent() const;

protected:
	UPROPERTY(BlueprintReadOnly, Category="BA|Health")
	float Health = 0.0f;

	UPROPERTY(BlueprintReadOnly, Category="BA|Health")
	float MaxHealth = 1.0f;
};
