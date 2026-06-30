// Copyright BrawlArena. All Rights Reserved.
#pragma once

#include "CoreMinimal.h"
#include "AbilitySystemInterface.h"
#include "GameFramework/PlayerState.h"
#include "BAPlayerState.generated.h"

class UAbilitySystemComponent;

/**
 * ABAPlayerState — player state for BrawlArena.
 *
 * M1: stub; high net-update frequency so it stays snappy.
 * M2+: GAS (AbilitySystemComponent + AttributeSet) lives in Blueprint subclass
 *      BP_BAPlayerState so ability state survives pawn death/respawn — standard
 *      GAS pattern for player characters.
 */
UCLASS()
class BRAWLARENA_API ABAPlayerState : public APlayerState, public IAbilitySystemInterface
{
	GENERATED_BODY()

public:
	ABAPlayerState();

	virtual UAbilitySystemComponent* GetAbilitySystemComponent() const override;

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "GAS", meta = (AllowPrivateAccess = "true"))
	TObjectPtr<class UBAAttributeSet> AttributeSet;
};
