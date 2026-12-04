# AWS icon, group and connector styles

Exact styles for the AWS rules in [`../SKILL.md`](../SKILL.md). Copy them
verbatim. The [validator](../scripts/validate-drawio.sh) rejects unknown
`resIcon`, `shape` and `grIcon` names and any gradient.

## Icon conventions

Three distinct forms — using the wrong one is off-brand:

| Use for | Style | Renders as |
|---------|-------|------------|
| **A service** (Amazon EC2, AWS Lambda) | `shape=mxgraph.aws4.resourceIcon;resIcon=<name>` + `fillColor=<category>;strokeColor=#ffffff` | Coloured square, white glyph |
| **A specific resource** (one ALB, one Lambda function) | `shape=mxgraph.aws4.<name>` + `fillColor=<category>;strokeColor=none` | Line-art glyph, no tile |
| **VPC components & external actors** (NAT gateway, Users) | `shape=mxgraph.aws4.resourceIcon;resIcon=<name>` + `fillColor=#ffffff;strokeColor=#232F3E` | White tile, dark glyph |

Shared base style for all three:

```
sketch=0;points=[[0,0,0],[0.25,0,0],[0.5,0,0],[0.75,0,0],[1,0,0],[0,1,0],[0.25,1,0],[0.5,1,0],[0.75,1,0],[1,1,0],[0,0.25,0],[0,0.5,0],[0,0.75,0],[1,0.25,0],[1,0.5,0],[1,0.75,0]];
outlineConnect=0;fontColor=#232F3E;gradientColor=none;dashed=0;
verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;
```

`gradientColor=none` is required. The current AWS icon set is **flat** — only 6 of 575 official icons use a gradient. Never emit `gradientColor=#RRGGBB` or `gradientDirection`.

### Category colours (current AWS palette)

| Category | fillColor | Examples |
|----------|-----------|----------|
| Compute | `#ED7100` | Amazon EC2, Amazon ECS, Amazon EKS, AWS Fargate, AWS Lambda, AWS Batch |
| Storage | `#7AA116` | Amazon S3, Amazon EBS, Amazon EFS, Amazon S3 Glacier, AWS Backup |
| Database | `#C925D1` | Amazon RDS, Amazon Aurora, Amazon DynamoDB, Amazon ElastiCache, Amazon Neptune |
| Networking & Content Delivery | `#8C4FFF` | Amazon VPC, Amazon CloudFront, Amazon Route 53, Elastic Load Balancing, AWS Direct Connect |
| Security, Identity & Compliance | `#DD344C` | AWS IAM, Amazon Cognito, AWS KMS, AWS WAF, AWS Shield, Amazon GuardDuty |
| App Integration & Management | `#E7157B` | Amazon SQS, Amazon SNS, Amazon EventBridge, AWS Step Functions, Amazon API Gateway, Amazon CloudWatch, AWS CloudFormation |
| Analytics | `#8C4FFF` | Amazon Kinesis Data Streams, Amazon Data Firehose, Amazon Athena, AWS Glue, Amazon EMR |
| Machine Learning | `#01A88D` | Amazon SageMaker AI, Amazon Bedrock, Amazon Comprehend, Amazon Textract |
| Developer Tools | `#C925D1` | AWS CodePipeline, AWS CodeBuild, AWS CodeDeploy |
| Neutral / actors | `#ffffff` + `strokeColor=#232F3E` | Users, Client, NAT gateway, internet gateway, AWS Certificate Manager |

Exact `resIcon` per service: **`aws-service-catalog.md`**. Machine-checkable name lists: `valid-aws4-resicons.tsv`, `valid-aws4-shapes.tsv`, `valid-aws4-groups.tsv`.

### Example: service icon

```xml
<mxCell id="10" value="Amazon EC2" style="sketch=0;points=[[0,0,0],[0.25,0,0],[0.5,0,0],[0.75,0,0],[1,0,0],[0,1,0],[0.25,1,0],[0.5,1,0],[0.75,1,0],[1,1,0],[0,0.25,0],[0,0.5,0],[0,0.75,0],[1,0.25,0],[1,0.5,0],[1,0.75,0]];outlineConnect=0;fontColor=#232F3E;gradientColor=none;fillColor=#ED7100;strokeColor=#ffffff;dashed=0;verticalLabelPosition=bottom;verticalAlign=top;align=center;html=1;fontSize=11;fontStyle=0;aspect=fixed;shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.ec2;" vertex="1" parent="4">
  <mxGeometry x="40" y="40" width="60" height="60" as="geometry" />
</mxCell>
```

## Group containers

Base style for every AWS group:

```
points=[[0,0],[0.25,0],[0.5,0],[0.75,0],[1,0],[1,0.25],[1,0.5],[1,0.75],[1,1],[0.75,1],[0.5,1],[0.25,1],[0,1],[0,0.75],[0,0.5],[0,0.25]];
outlineConnect=0;gradientColor=none;html=1;whiteSpace=wrap;fontSize=12;fontStyle=0;shape=mxgraph.aws4.group;
verticalAlign=top;align=left;spacingLeft=30;labelBackgroundColor=none;container=1;pointerEvents=0;
collapsible=0;recursiveResize=0;
```

`spacingLeft=30` clears the `grIcon` badge. `pointerEvents=0` stops the container capturing child connections.

| Group | grIcon | strokeColor | fillColor | fontColor | dashed |
|-------|--------|-------------|-----------|-----------|--------|
| AWS Cloud | `group_aws_cloud_alt` | `#232F3E` | none | `#232F3E` | 0 |
| AWS Account | `group_account` | `#CD2264` | none | `#CD2264` | 0 |
| Region | `group_region` | `#00A4A6` | none | `#00A4A6` | 1 |
| Availability Zone | `group_availability_zone` | `#00A4A6` | none | `#00A4A6` | 1 |
| VPC | `group_vpc` | `#8C4FFF` | none | `#8C4FFF` | 0 |
| Public subnet | `group_security_group` | `#7AA116` | `#E9F3D2` | `#248814` | 0 |
| Private subnet | `group_security_group` | `#00A4A6` | `#E6F6F7` | `#147EBA` | 0 |
| Security group | `group_security_group` | `#DD344C` | `#F2DEDE` | `#DD344C` | 0 |
| Auto Scaling group | `group_auto_scaling_group` | `#ED7100` | none | `#ED7100` | 1 |
| Corporate data center | `group_corporate_data_center` | `#7D8998` | none | `#5A6C86` | 0 |

Nesting order: External actors → AWS Cloud → AWS Account → Region → VPC → Availability Zone → Subnet → services.

The stroke colours above are AWS's current architecture-diagram convention (VPC in the Networking purple, subnets in their public/private colours). draw.io's shape picker still ships several of these groups with a neutral grey default (`#879196` for Region, VPC and Auto Scaling; `#545B64` for Availability Zone). Prefer the table — it is the deliberate choice, not a mistake. `valid-aws4-groups.tsv` records draw.io's shipped defaults if you need them.

Placement by scope:

- **Outside Region** (global): Amazon Route 53, Amazon CloudFront, AWS IAM, AWS WAF
- **In Region, outside VPC**: Amazon S3, Amazon DynamoDB, Amazon SQS, Amazon SNS, AWS Lambda, Amazon API Gateway
- **In VPC, outside subnet**: NAT gateway, internet gateway, Elastic Load Balancing
- **In subnet**: Amazon EC2, Amazon RDS, Amazon ElastiCache

Annotate CIDR blocks on VPC and subnets, and mark Multi-AZ / Auto Scaling where relevant.

## Connector styles

| Meaning | Style |
|---------|-------|
| Synchronous data flow | `edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=20;html=1;endArrow=open;endFill=0;strokeColor=#545B64;strokeWidth=2;` |
| Async / event | same + `dashed=1;strokeColor=#E7157B;` |
| Encrypted | same + `dashed=1;dashPattern=5 5;strokeColor=#DD344C;endArrow=classic;endFill=1;` |

Always add `fontSize=10;labelBackgroundColor=#FFFFFF;` when the edge carries a label. Label edges with the protocol and port (`HTTPS 443`, `TCP 5432`).
