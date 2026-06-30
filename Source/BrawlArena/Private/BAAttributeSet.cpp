// Copyright © 2024-2026 Sk8r. All rights reserved.

#include "BAAttributeSet.h"

#include "Net/UnrealNetwork.h"

UBAAttributeSet::UBAAttributeSet(const FObjectInitializer& ObjectInitializer)
    : Super(ObjectInitializer)
{
    Health = 1000.0f;
    MaxHealth = 1000.0f;
    SuperCharge = 0.0f;
    Damage = 1.0f;
}

void UBAAttributeSet::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
    Super::GetLifetimeReplicatedProps(OutLifetimeProps);

    DOREPLIFETIME(UBAAttributeSet, Health);
    DOREPLIFETIME(UBAAttributeSet, MaxHealth);
    DOREPLIFETIME(UBAAttributeSet, SuperCharge);
    DOREPLIFETIME(UBAAttributeSet, Damage);
}

void UBAAttributeSet::OnRep_Health()
{
}

void UBAAttributeSet::OnRep_MaxHealth()
{
}

void UBAAttributeSet::OnRep_SuperCharge()
{
}

void UBAAttributeSet::OnRep_Damage()
{
}

void UBAAttributeSet::SetHealth(float NewHealth)
{
    Health = FMath::Clamp(NewHealth, 0.0f, MaxHealth);
}

void UBAAttributeSet::SetMaxHealth(float NewMaxHealth)
{
    MaxHealth = NewMaxHealth;
    // Clamp Health to new MaxHealth
    Health = FMath::Clamp(Health, 0.0f, MaxHealth);
}

void UBAAttributeSet::SetSuperCharge(float NewSuperCharge)
{
    SuperCharge = FMath::Clamp(NewSuperCharge, 0.0f, 100.0f);
}

void UBAAttributeSet::SetDamage(float NewDamage)
{
    Damage = FMath::Clamp(NewDamage, 0.0f, 10.0f);
}

void UBAAttributeSet::ApplyDamage(float DamageAmount)
{
    Health = FMath::Clamp(Health - DamageAmount * Damage, 0.0f, MaxHealth);
}

void UBAAttributeSet::Heal(float HealAmount)
{
    Health += HealAmount;
    // Clamp Health to MaxHealth
    Health = FMath::Clamp(Health, 0.0f, MaxHealth);
}

void UBAAttributeSet::AddSuperCharge(float ChargeAmount)
{
    SuperCharge += ChargeAmount;
    // Clamp SuperCharge to 100
    SuperCharge = FMath::Clamp(SuperCharge, 0.0f, 100.0f);
}
