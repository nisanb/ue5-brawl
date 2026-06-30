// Copyright BrawlArena. All Rights Reserved.

#include "BACharacter.h"

#include "Animation/AnimSequenceBase.h"
#include "AbilitySystemComponent.h"
#include "AbilitySystemInterface.h"
#include "BAProjectile.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/SpringArmComponent.h"

#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "InputActionValue.h"

// ─── Constructor ─────────────────────────────────────────────────────────────

ABACharacter::ABACharacter()
{
	PrimaryActorTick.bCanEverTick = true;

	// ── Spring arm ────────────────────────────────────────────────────────────
	SpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("SpringArm"));
	SpringArm->SetupAttachment(RootComponent);
	SpringArm->TargetArmLength = 900.f;
	SpringArm->SetRelativeRotation(FRotator(-50.f, 0.f, 0.f));
	SpringArm->bUsePawnControlRotation = false;
	SpringArm->bInheritPitch = false;
	SpringArm->bInheritYaw  = false;
	SpringArm->bInheritRoll = false;
	SpringArm->bDoCollisionTest = true;

	// ── Camera ────────────────────────────────────────────────────────────────
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(SpringArm, USpringArmComponent::SocketName);
	Camera->bUsePawnControlRotation = false;

	// ── Character movement ────────────────────────────────────────────────────
	UCharacterMovementComponent* CMC = GetCharacterMovement();
	CMC->bOrientRotationToMovement  = true;
	CMC->RotationRate               = FRotator(0.f, 720.f, 0.f);
	CMC->MaxWalkSpeed               = 600.f;
	CMC->MinAnalogWalkSpeed         = 20.f;
	CMC->BrakingDecelerationWalking = 2000.f;
	CMC->GravityScale               = 1.5f;
	CMC->JumpZVelocity              = 600.f;
	CMC->AirControl                 = 0.35f;

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw   = false;
	bUseControllerRotationRoll  = false;

	bReplicates = true;
	SetReplicateMovement(true);
}

// ─── PostInitializeComponents ────────────────────────────────────────────────

void ABACharacter::PostInitializeComponents()
{
	Super::PostInitializeComponents();

	USkeletalMeshComponent* LeaderMesh = GetMesh();
	if (!LeaderMesh) return;

	for (USkeletalMesh* Part : AdditionalMeshParts)
	{
		if (!Part) continue;

		USkeletalMeshComponent* PartComp = NewObject<USkeletalMeshComponent>(this);
		PartComp->SetupAttachment(LeaderMesh);
		PartComp->SetSkeletalMesh(Part);
		PartComp->RegisterComponent();
		PartComp->SetLeaderPoseComponent(LeaderMesh);
		ModularPartComponents.Add(PartComp);
	}
}

UAbilitySystemComponent* ABACharacter::GetAbilitySystemComponent() const
{
	const APlayerState* PS = GetPlayerState();
	const IAbilitySystemInterface* AbilityOwner = Cast<IAbilitySystemInterface>(PS);
	return AbilityOwner ? AbilityOwner->GetAbilitySystemComponent() : nullptr;
}

// ─── BeginPlay ───────────────────────────────────────────────────────────────

void ABACharacter::BeginPlay()
{
	Super::BeginPlay();

	if (UAbilitySystemComponent* ASC = GetAbilitySystemComponent())
	{
		ASC->InitAbilityActorInfo(GetPlayerState(), this);
	}

	// Register the Enhanced Input Mapping Context
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			if (DefaultMappingContext)
			{
				Subsystem->AddMappingContext(DefaultMappingContext, 0);
			}
		}
	}
}

// ─── SetupPlayerInputComponent ────────────────────────────────────────────────

void ABACharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	if (UEnhancedInputComponent* EIC = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		if (MoveAction)
		{
			EIC->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ABACharacter::Move);
		}
		if (LookAction)
		{
			EIC->BindAction(LookAction, ETriggerEvent::Triggered, this, &ABACharacter::Look);
		}
		if (FireAction)
		{
			EIC->BindAction(FireAction, ETriggerEvent::Started, this, &ABACharacter::FirePressed);
		}
		if (CastAction)
		{
			EIC->BindAction(CastAction, ETriggerEvent::Started, this, &ABACharacter::FirePressed);
		}
	}
}

// ─── Move / Look ─────────────────────────────────────────────────────────────

void ABACharacter::Move(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (!Controller || Axis.IsNearlyZero()) return;

	const FRotator CamYaw(0.f, SpringArm->GetComponentRotation().Yaw, 0.f);
	const FVector  ForwardDir = FRotationMatrix(CamYaw).GetUnitAxis(EAxis::X);
	const FVector  RightDir   = FRotationMatrix(CamYaw).GetUnitAxis(EAxis::Y);

	AddMovementInput(ForwardDir, Axis.Y);
	AddMovementInput(RightDir,   Axis.X);
}

void ABACharacter::Look(const FInputActionValue& Value)
{
	// Reserved for M2 aim-at-cursor; currently a no-op.
}

// ─── Tick ─────────────────────────────────────────────────────────────────────

void ABACharacter::FirePressed(const FInputActionValue& Value)
{
	if (!EmberBoltProjectileClass)
	{
		return;
	}

	const UWorld* World = GetWorld();
	const float CurrentTime = World ? World->GetTimeSeconds() : 0.0f;
	if (CurrentTime - LastEmberBoltTime < EmberBoltCooldown)
	{
		return;
	}

	LastEmberBoltTime = CurrentTime;

	const FVector FireDirection = GetActorForwardVector().GetSafeNormal();
	const FVector SpawnLocation =
		GetActorLocation()
		+ FireDirection * EmberBoltMuzzleOffset.X
		+ GetActorRightVector() * EmberBoltMuzzleOffset.Y
		+ FVector::UpVector * EmberBoltMuzzleOffset.Z;

	ServerFireEmberBolt(SpawnLocation, FireDirection);
	OnEmberBoltFired();
}

void ABACharacter::ServerFireEmberBolt_Implementation(
	FVector_NetQuantize SpawnLocation,
	FVector_NetQuantizeNormal FireDirection)
{
	if (!EmberBoltProjectileClass || FireDirection.IsNearlyZero())
	{
		return;
	}

	UWorld* World = GetWorld();
	if (!World)
	{
		return;
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.Owner = this;
	SpawnParams.Instigator = this;
	SpawnParams.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;

	ABAProjectile* Projectile = World->SpawnActor<ABAProjectile>(
		EmberBoltProjectileClass,
		SpawnLocation,
		FireDirection.Rotation(),
		SpawnParams);

	if (Projectile)
	{
		Projectile->SetSourceActor(this);
		Projectile->SetDamage(EmberBoltDamage);
	}
}

ABAProjectile* ABACharacter::FireEmberBoltForTest()
{
	if (!EmberBoltProjectileClass)
	{
		return nullptr;
	}

	const FVector FireDirection = GetActorForwardVector().GetSafeNormal();
	const FVector SpawnLocation =
		GetActorLocation()
		+ FireDirection * EmberBoltMuzzleOffset.X
		+ GetActorRightVector() * EmberBoltMuzzleOffset.Y
		+ FVector::UpVector * EmberBoltMuzzleOffset.Z;

	UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}

	FActorSpawnParameters SpawnParams;
	SpawnParams.Owner = this;
	SpawnParams.Instigator = this;
	SpawnParams.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;

	ABAProjectile* Projectile = World->SpawnActor<ABAProjectile>(
		EmberBoltProjectileClass,
		SpawnLocation,
		FireDirection.Rotation(),
		SpawnParams);

	if (Projectile)
	{
		Projectile->SetSourceActor(this);
		Projectile->SetDamage(EmberBoltDamage);
	}

	return Projectile;
}

void ABACharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const bool bMoving = GetVelocity().Size2D() > 10.f;
	if (bMoving != bWasMoving)
	{
		bWasMoving = bMoving;
		if (USkeletalMeshComponent* MeshComp = GetMesh())
		{
			if (UAnimSequenceBase* Anim = bMoving ? WalkAnim : IdleAnim)
			{
				MeshComp->PlayAnimation(Anim, true);
			}
		}
	}
}
