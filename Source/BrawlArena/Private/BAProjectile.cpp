// Copyright BrawlArena. All Rights Reserved.

#include "BAProjectile.h"

#include "AbilitySystemBlueprintLibrary.h"
#include "AbilitySystemComponent.h"
#include "BAASC.h"
#include "BAAttributeSet.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/ProjectileMovementComponent.h"
#include "GameFramework/PlayerState.h"
#include "NiagaraComponent.h"
#include "UObject/ConstructorHelpers.h"

ABAProjectile::ABAProjectile()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	SetReplicateMovement(true);
	InitialLifeSpan = 3.0f;

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(18.f);
	Collision->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Collision->SetNotifyRigidBodyCollision(true);
	RootComponent = Collision;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetRelativeScale3D(FVector(0.35f));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(
		TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (SphereMesh.Succeeded())
	{
		Mesh->SetStaticMesh(SphereMesh.Object);
	}

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(RootComponent);
	Glow->SetIntensity(5000.f);
	Glow->SetAttenuationRadius(400.f);
	Glow->SetLightColor(FLinearColor(1.0f, 0.45f, 0.1f));
	Glow->SetCastShadows(false);

	Trail = CreateDefaultSubobject<UNiagaraComponent>(TEXT("Trail"));
	Trail->SetupAttachment(RootComponent);

	Movement = CreateDefaultSubobject<UProjectileMovementComponent>(TEXT("Movement"));
	Movement->InitialSpeed = 2200.f;
	Movement->MaxSpeed = 2200.f;
	Movement->ProjectileGravityScale = 0.f;
	Movement->bRotationFollowsVelocity = true;
}

void ABAProjectile::BeginPlay()
{
	Super::BeginPlay();

	if (!SourceActor)
	{
		SourceActor = GetOwner();
	}
	if (SourceActor)
	{
		Collision->IgnoreActorWhenMoving(SourceActor, true);
	}

	Collision->OnComponentHit.AddDynamic(this, &ABAProjectile::HandleHit);
}

void ABAProjectile::HandleHit(
	UPrimitiveComponent* HitComponent,
	AActor* OtherActor,
	UPrimitiveComponent* OtherComponent,
	FVector NormalImpulse,
	const FHitResult& Hit)
{
	if (!OtherActor || OtherActor == this || OtherActor == SourceActor)
	{
		return;
	}

	if (HasAuthority())
	{
		ApplyDamageToActor(OtherActor);
	}

	Destroy();
}

void ABAProjectile::ApplyDamageToActor(AActor* TargetActor) const
{
	if (UAbilitySystemComponent* ASC =
		UAbilitySystemBlueprintLibrary::GetAbilitySystemComponent(TargetActor))
	{
		if (UBAASC* BAASC = Cast<UBAASC>(ASC))
		{
			BAASC->ApplyDamage(TargetActor, DamageAmount);
			return;
		}
	}

	if (UBAAttributeSet* AttributeSet = FindAttributeSet(TargetActor))
	{
		AttributeSet->ApplyDamage(DamageAmount);
	}
}

UBAAttributeSet* ABAProjectile::FindAttributeSet(AActor* TargetActor) const
{
	if (!TargetActor)
	{
		return nullptr;
	}

	if (UAbilitySystemComponent* ASC =
		UAbilitySystemBlueprintLibrary::GetAbilitySystemComponent(TargetActor))
	{
		return const_cast<UBAAttributeSet*>(ASC->GetSet<UBAAttributeSet>());
	}

	const APawn* TargetPawn = Cast<APawn>(TargetActor);
	APlayerState* TargetPlayerState = TargetPawn ? TargetPawn->GetPlayerState() : nullptr;
	if (TargetPlayerState)
	{
		if (UAbilitySystemComponent* ASC =
			UAbilitySystemBlueprintLibrary::GetAbilitySystemComponent(TargetPlayerState))
		{
			return const_cast<UBAAttributeSet*>(ASC->GetSet<UBAAttributeSet>());
		}
	}

	return nullptr;
}
