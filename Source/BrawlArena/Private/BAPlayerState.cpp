// Copyright BrawlArena. All Rights Reserved.

#include "BAPlayerState.h"

#include "AbilitySystemComponent.h"
#include "BAAttributeSet.h"

ABAPlayerState::ABAPlayerState()
{
	// Raise net update rate so PlayerState stays in sync.
	SetNetUpdateFrequency(100.f);
	SetMinNetUpdateFrequency(66.f);

	AttributeSet = CreateDefaultSubobject<UBAAttributeSet>(TEXT("AttributeSet"));
}

UAbilitySystemComponent* ABAPlayerState::GetAbilitySystemComponent() const
{
	return FindComponentByClass<UAbilitySystemComponent>();
}

void ABAPlayerState::BeginPlay()
{
	Super::BeginPlay();

	if (UAbilitySystemComponent* ASC = GetAbilitySystemComponent())
	{
		ASC->AddAttributeSetSubobject(AttributeSet.Get());
	}
}
