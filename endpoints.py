endpoints = {
    'wb': {
        'category': {
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/items'
            },
            'items': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/items'
            },
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/by_date'
            },
            'brands': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/brands'
            },
            'sellers': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/sellers'
            },
            'price_segmentation': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/price_segmentation'
            },
            'categories': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/categories'
            },
            'subjects': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/subjects'
            },
            'list': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/category/list'
            }
        },
        'brand': {
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/brand/by_date'
            },
            'categories': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/brand/categories'
            },
            'sellers': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/brand/sellers'
            }
        },
        'seller': {
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/seller/by_date'
            },
            'categories': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/seller/categories'
            },
            'brands': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/seller/brands'
            }
        },
        'item': {
            'list': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/items'
            },
            'full': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/wb/items/{id}/full'
            },
            'comments': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/wb/items/{id}/comments'
            }
        },
        'groups': {
            'list': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/wb/groups'
            },
            'items': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/groups/items'
            },
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/wb/groups/by_date'
            }
        }
    },
    'oz': {
        'category': {
            'general': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/items'
            },
            'items': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/items'
            },
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/by_date'
            },
            'brands': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/brands'
            },
            'sellers': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/sellers'
            },
            'price_segmentation': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/price_segmentation'
            },
            'categories': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/categories'
            },
            'niches': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/niches'
            },
            'list': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/category/list'
            }
        },
        'brand': {
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/brand/by_date'
            },
            'categories': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/brand/categories'
            },
            'sellers': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/brand/sellers'
            }
        },
        'seller': {
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/seller/by_date'
            },
            'categories': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/seller/categories'
            },
            'brands': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/seller/brands'
            }
        },
        'item': {
            'list': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/items'
            },
            'full': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/oz/items/{id}/full'
            },
            'comments': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/oz/items/{id}/comments'
            },
            'versions': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/oz/items/{id}/versions'
            },
            'version': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/oz/items/{id}/versions/{hash}'
            }
        },
        'groups': {
            'list': {
                'method': 'GET',
                'url': 'https://mpstats.io/api/analytics/v1/oz/groups'
            },
            'items': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/groups/items'
            },
            'by_date': {
                'method': 'POST',
                'url': 'https://mpstats.io/api/analytics/v1/oz/groups/by_date'
            }
        }
    }
}
