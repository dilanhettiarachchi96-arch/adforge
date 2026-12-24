# Client onboarding guide

## Add a new client

cp -R clients/_template clients/my_new_client

Edit:

clients/my_new_client/brand.yaml

Add real files:

clients/my_new_client/assets/logo.png
clients/my_new_client/assets/product_1.png

Validate:

python make_ad.py --client my_new_client --stage validate
